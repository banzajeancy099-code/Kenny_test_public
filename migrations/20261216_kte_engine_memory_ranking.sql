-- KTE engine memory, history and certified ranking schema.
-- Applies only to the dedicated KTE Neon branch.
CREATE TABLE IF NOT EXISTS public.kte_engine_registry (
 engine_id text PRIMARY KEY, display_name text NOT NULL, competition_id text NOT NULL,
 competition_name text NOT NULL, engine_family text NOT NULL DEFAULT 'KTE',
 status text NOT NULL DEFAULT 'building' CHECK (status IN ('building','awaiting_certification','certified','retired')),
 created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE (engine_family, competition_id)
);
CREATE TABLE IF NOT EXISTS public.kte_engine_snapshots (
 snapshot_id text PRIMARY KEY, engine_id text NOT NULL REFERENCES public.kte_engine_registry(engine_id),
 season_id text, snapshot_kind text NOT NULL CHECK (snapshot_kind IN ('knowledge','longitudinal','training_evaluation','release')),
 version_label text NOT NULL, decision_time timestamptz NOT NULL,
 status text NOT NULL CHECK (status IN ('draft','awaiting_evidence','validated','rejected')),
 accepted_observations integer NOT NULL DEFAULT 0 CHECK (accepted_observations >= 0),
 rejected_observations integer NOT NULL DEFAULT 0 CHECK (rejected_observations >= 0),
 evidence_fingerprint text, payload jsonb NOT NULL DEFAULT '{}'::jsonb, created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE (engine_id, snapshot_kind, version_label)
);
CREATE TABLE IF NOT EXISTS public.kte_engine_scores (
 score_id text PRIMARY KEY, engine_id text NOT NULL REFERENCES public.kte_engine_registry(engine_id),
 snapshot_id text REFERENCES public.kte_engine_snapshots(snapshot_id), evaluation_period text NOT NULL,
 metric_key text NOT NULL, metric_label text NOT NULL, metric_value numeric,
 sample_size integer NOT NULL DEFAULT 0 CHECK (sample_size >= 0), certified boolean NOT NULL DEFAULT false,
 evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb, evaluation_method text NOT NULL,
 evaluated_at timestamptz NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS public.kte_engine_rankings (
 ranking_id text PRIMARY KEY, engine_id text NOT NULL REFERENCES public.kte_engine_registry(engine_id),
 competition_id text NOT NULL, ranking_period text NOT NULL, ranking_version text NOT NULL,
 position integer CHECK (position IS NULL OR position > 0), composite_score numeric,
 ranking_status text NOT NULL CHECK (ranking_status IN ('provisional','awaiting_certification','certified','not_ranked')),
 score_breakdown jsonb NOT NULL DEFAULT '{}'::jsonb,
 evaluated_engine_count integer NOT NULL DEFAULT 0 CHECK (evaluated_engine_count >= 0),
 generated_at timestamptz NOT NULL,
 UNIQUE (competition_id, ranking_period, ranking_version, engine_id)
);
CREATE TABLE IF NOT EXISTS public.kte_engine_story_events (
 story_event_id text PRIMARY KEY, engine_id text NOT NULL REFERENCES public.kte_engine_registry(engine_id),
 snapshot_id text REFERENCES public.kte_engine_snapshots(snapshot_id),
 event_type text NOT NULL CHECK (event_type IN ('memory_created','evidence_added','evidence_corrected','trend_detected','structural_change_observed','evaluation_completed','ranking_changed','certification_changed','note')),
 occurred_at timestamptz NOT NULL, title text NOT NULL, narrative text NOT NULL,
 evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb, metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
 visibility text NOT NULL DEFAULT 'engine_viewers' CHECK (visibility IN ('engine_viewers','maintainers')),
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS kte_engine_snapshots_engine_time_idx ON public.kte_engine_snapshots(engine_id, decision_time DESC);
CREATE INDEX IF NOT EXISTS kte_engine_scores_engine_period_idx ON public.kte_engine_scores(engine_id, evaluation_period, metric_key);
CREATE INDEX IF NOT EXISTS kte_engine_rankings_comp_period_idx ON public.kte_engine_rankings(competition_id, ranking_period, position);
CREATE INDEX IF NOT EXISTS kte_engine_story_engine_time_idx ON public.kte_engine_story_events(engine_id, occurred_at);
CREATE OR REPLACE VIEW public.kte_engine_ranking_board AS
 SELECT r.competition_id, e.competition_name, r.ranking_period, r.ranking_version,
        r.position, e.engine_id, e.display_name, r.composite_score,
        r.ranking_status, r.score_breakdown, r.evaluated_engine_count, r.generated_at
 FROM public.kte_engine_rankings r JOIN public.kte_engine_registry e USING (engine_id)
 WHERE r.ranking_status = 'certified' AND e.status = 'certified';
COMMENT ON TABLE public.kte_engine_registry IS 'One independent KTE engine per competition; no cross-competition mixing.';
COMMENT ON TABLE public.kte_engine_snapshots IS 'Versioned knowledge snapshots with evidence counts and decision time.';
COMMENT ON TABLE public.kte_engine_scores IS 'Auditable evaluation metrics; betting odds are prohibited.';
COMMENT ON TABLE public.kte_engine_rankings IS 'Competition-scoped rankings; certified rows only appear in ranking board.';
COMMENT ON TABLE public.kte_engine_story_events IS 'Chronological evidence-linked narrative events for each Kenny engine.';
