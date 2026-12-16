-- KTE chronological story pipeline: ordered, append-only, engine-specific Neon writes.
-- Target: the dedicated kenny-football-history project only; never production.
-- Apply through the reviewed migration workflow, not from the data collector.

CREATE TABLE IF NOT EXISTS public.kte_story_runs (
    run_id uuid PRIMARY KEY,
    competition_id text NOT NULL,
    competition_name text NOT NULL,
    season_id text NOT NULL,
    season_order smallint NOT NULL CHECK (season_order BETWEEN 0 AND 3),
    season_track text NOT NULL CHECK (season_track IN ('historical', 'current')),
    run_version integer NOT NULL DEFAULT 1 CHECK (run_version > 0),
    status text NOT NULL DEFAULT 'building'
        CHECK (status IN ('building', 'blocked', 'completed', 'abandoned')),
    source_manifest_fingerprint text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    completed_at timestamptz,
    UNIQUE (competition_id, season_id, season_track, run_version),
    CHECK (
        (season_track = 'historical' AND season_order BETWEEN 0 AND 2
            AND season_id IN ('2023/24', '2024/25', '2025/26'))
        OR
        (season_track = 'current' AND season_order = 3 AND season_id = '2026/27')
    )
);

CREATE TABLE IF NOT EXISTS public.kte_story_engine_registry (
    engine_key text PRIMARY KEY,
    competition_id text NOT NULL,
    engine_domain text NOT NULL CHECK (engine_domain IN
        ('championship', 'clubs', 'mercato', 'players', 'longitudinal')),
    display_name text NOT NULL,
    status text NOT NULL DEFAULT 'building'
        CHECK (status IN ('building', 'awaiting_certification', 'certified', 'retired')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (competition_id, engine_domain)
);

CREATE TABLE IF NOT EXISTS public.kte_story_steps (
    step_id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES public.kte_story_runs(run_id),
    step_order integer NOT NULL CHECK (step_order >= 0),
    stage_key text NOT NULL,
    event_time timestamptz NOT NULL,
    decision_time timestamptz NOT NULL,
    input_fingerprint text NOT NULL,
    status text NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'running', 'completed', 'blocked')),
    title text NOT NULL,
    narrative text NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    completed_at timestamptz,
    UNIQUE (run_id, step_order),
    UNIQUE (run_id, stage_key),
    UNIQUE (run_id, step_id)
);

CREATE TABLE IF NOT EXISTS public.kte_story_step_dependencies (
    run_id uuid NOT NULL,
    step_id uuid NOT NULL,
    depends_on_step_id uuid NOT NULL,
    PRIMARY KEY (step_id, depends_on_step_id),
    CHECK (step_id <> depends_on_step_id),
    FOREIGN KEY (run_id, step_id)
        REFERENCES public.kte_story_steps(run_id, step_id),
    FOREIGN KEY (run_id, depends_on_step_id)
        REFERENCES public.kte_story_steps(run_id, step_id)
);

CREATE TABLE IF NOT EXISTS public.kte_engine_story_writes (
    write_id text PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES public.kte_story_runs(run_id),
    step_id uuid NOT NULL,
    engine_key text NOT NULL REFERENCES public.kte_story_engine_registry(engine_key),
    engine_domain text NOT NULL CHECK (engine_domain IN
        ('championship', 'clubs', 'mercato', 'players', 'longitudinal')),
    competition_id text NOT NULL,
    season_id text NOT NULL,
    season_order smallint NOT NULL CHECK (season_order BETWEEN 0 AND 3),
    scope_type text NOT NULL,
    scope_id text NOT NULL,
    dimension text NOT NULL,
    payload jsonb NOT NULL,
    evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb,
    source_fingerprint text NOT NULL,
    source_name text NOT NULL,
    observed_at timestamptz,
    available_at timestamptz,
    temporal_classification text NOT NULL CHECK (temporal_classification IN
        ('pre_match_certified', 'retrospective_only', 'availability_unknown')),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (run_id, step_id)
        REFERENCES public.kte_story_steps(run_id, step_id),
    UNIQUE (step_id, engine_domain, scope_type, scope_id, dimension, source_fingerprint),
    CHECK (
        temporal_classification <> 'pre_match_certified'
        OR (observed_at IS NOT NULL AND available_at IS NOT NULL
            AND observed_at <= available_at)
    )
);

CREATE TABLE IF NOT EXISTS public.kte_engine_story_events (
    story_event_id text PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES public.kte_story_runs(run_id),
    step_id uuid NOT NULL,
    engine_key text NOT NULL REFERENCES public.kte_story_engine_registry(engine_key),
    engine_domain text NOT NULL CHECK (engine_domain IN
        ('championship', 'clubs', 'mercato', 'players', 'longitudinal')),
    step_order integer NOT NULL,
    event_time timestamptz NOT NULL,
    event_type text NOT NULL,
    title text NOT NULL,
    narrative text NOT NULL,
    evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (run_id, step_id)
        REFERENCES public.kte_story_steps(run_id, step_id),
    UNIQUE (step_id, engine_key, event_type)
);

CREATE INDEX IF NOT EXISTS kte_story_steps_run_order_idx
    ON public.kte_story_steps(run_id, step_order);
CREATE INDEX IF NOT EXISTS kte_engine_story_writes_scope_idx
    ON public.kte_engine_story_writes(competition_id, season_id, engine_domain, scope_type, scope_id);
CREATE INDEX IF NOT EXISTS kte_engine_story_writes_temporal_idx
    ON public.kte_engine_story_writes(available_at, temporal_classification);
CREATE INDEX IF NOT EXISTS kte_engine_story_events_timeline_idx
    ON public.kte_engine_story_events(run_id, step_order, engine_domain);

CREATE OR REPLACE FUNCTION public.kte_guard_story_step_completion()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.status = 'completed' AND OLD.status IS DISTINCT FROM 'completed' THEN
        IF NEW.step_order > 0 AND NOT EXISTS (
            SELECT 1 FROM public.kte_story_steps previous
            WHERE previous.run_id = NEW.run_id
              AND previous.step_order = NEW.step_order - 1
              AND previous.status = 'completed'
        ) THEN
            RAISE EXCEPTION 'KTE story step % cannot complete before its immediate predecessor',
                NEW.stage_key;
        END IF;
        IF EXISTS (
            SELECT 1
            FROM public.kte_story_step_dependencies dependency
            JOIN public.kte_story_steps prerequisite
              ON prerequisite.run_id = dependency.run_id
             AND prerequisite.step_id = dependency.depends_on_step_id
            WHERE dependency.run_id = NEW.run_id
              AND dependency.step_id = NEW.step_id
              AND prerequisite.status <> 'completed'
        ) THEN
            RAISE EXCEPTION 'KTE story step % has incomplete dependencies', NEW.stage_key;
        END IF;
        NEW.completed_at := COALESCE(NEW.completed_at, now());
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS kte_story_step_completion_guard ON public.kte_story_steps;
CREATE TRIGGER kte_story_step_completion_guard
BEFORE UPDATE OF status ON public.kte_story_steps
FOR EACH ROW EXECUTE FUNCTION public.kte_guard_story_step_completion();

CREATE OR REPLACE FUNCTION public.kte_guard_story_write_temporal()
RETURNS trigger LANGUAGE plpgsql AS $
DECLARE
    step_decision_time timestamptz;
BEGIN
    IF NEW.temporal_classification = 'pre_match_certified' THEN
        SELECT decision_time INTO step_decision_time
        FROM public.kte_story_steps
        WHERE run_id = NEW.run_id AND step_id = NEW.step_id;
        IF step_decision_time IS NULL
           OR NEW.observed_at IS NULL
           OR NEW.available_at IS NULL
           OR NEW.observed_at > NEW.available_at
           OR NEW.available_at > step_decision_time - interval '3 hours' THEN
            RAISE EXCEPTION 'KTE pre-match evidence must have valid provenance and be available at least three hours before decision_time';
        END IF;
    END IF;
    RETURN NEW;
END;
$;

DROP TRIGGER IF EXISTS kte_story_write_temporal_guard ON public.kte_engine_story_writes;
CREATE TRIGGER kte_story_write_temporal_guard
BEFORE INSERT ON public.kte_engine_story_writes
FOR EACH ROW EXECUTE FUNCTION public.kte_guard_story_write_temporal();

CREATE OR REPLACE FUNCTION public.kte_reject_story_mutation()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'KTE story records are append-only; add a correction/revision instead';
END;
$$;

DROP TRIGGER IF EXISTS kte_engine_story_writes_immutable ON public.kte_engine_story_writes;
CREATE TRIGGER kte_engine_story_writes_immutable
BEFORE UPDATE OR DELETE ON public.kte_engine_story_writes
FOR EACH ROW EXECUTE FUNCTION public.kte_reject_story_mutation();

DROP TRIGGER IF EXISTS kte_engine_story_events_immutable ON public.kte_engine_story_events;
CREATE TRIGGER kte_engine_story_events_immutable
BEFORE UPDATE OR DELETE ON public.kte_engine_story_events
FOR EACH ROW EXECUTE FUNCTION public.kte_reject_story_mutation();

COMMENT ON TABLE public.kte_story_runs IS
    'One strictly ordered historical/current-season replay per independent competition.';
COMMENT ON TABLE public.kte_story_steps IS
    'Ordered season timeline. A step cannot complete before the immediately preceding step.';
COMMENT ON TABLE public.kte_engine_story_writes IS
    'Append-only, idempotent, domain-specific writes with source and temporal provenance.';
COMMENT ON TABLE public.kte_engine_story_events IS
    'Append-only narrative events emitted separately by each KTE memory engine.';
