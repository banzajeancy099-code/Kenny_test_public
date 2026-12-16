-- KTE memory item normalization and ranking protocol support.
-- Branch-only migration. No training data is inserted by this migration.
CREATE TABLE IF NOT EXISTS public.kte_engine_memory_items (
    memory_item_id text PRIMARY KEY,
    engine_id text NOT NULL REFERENCES public.kte_engine_registry(engine_id) ON DELETE RESTRICT,
    snapshot_id text NOT NULL REFERENCES public.kte_engine_snapshots(snapshot_id) ON DELETE RESTRICT,
    competition_id text NOT NULL,
    memory_layer text NOT NULL CHECK (memory_layer IN
      ('championship','clubs','mercato','players','longitudinal')),
    scope_type text,
    scope_id text,
    season_id text,
    phase smallint CHECK (phase IS NULL OR phase BETWEEN 1 AND 6),
    dimension text,
    payload jsonb NOT NULL,
    evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (snapshot_id, memory_layer, memory_item_id)
);
CREATE INDEX IF NOT EXISTS kte_engine_memory_items_engine_layer_idx
  ON public.kte_engine_memory_items(engine_id, memory_layer, created_at DESC);
CREATE INDEX IF NOT EXISTS kte_engine_memory_items_scope_idx
  ON public.kte_engine_memory_items(competition_id, scope_type, scope_id, season_id, phase);

COMMENT ON TABLE public.kte_engine_memory_items IS
'Normalized five-layer KTE memory items. Every item is tied to an immutable snapshot and evidence references; no odds/cotes.';
COMMENT ON COLUMN public.kte_engine_memory_items.memory_layer IS
'Four fact layers plus longitudinal change layer; championship engines remain isolated by competition_id.';

-- Ownership mapping is prepared, but policies are not enabled until the app
-- identity provider and trusted JWT path are configured and verified.
CREATE TABLE IF NOT EXISTS public.kte_engine_viewer_access (
    engine_id text NOT NULL REFERENCES public.kte_engine_registry(engine_id) ON DELETE CASCADE,
    principal_id text NOT NULL,
    access_level text NOT NULL DEFAULT 'viewer' CHECK (access_level IN ('viewer','maintainer')),
    granted_at timestamptz NOT NULL DEFAULT now(),
    granted_by text,
    PRIMARY KEY (engine_id, principal_id)
);
COMMENT ON TABLE public.kte_engine_viewer_access IS
'Maps verified application identity subjects to engine history. Not an authorization boundary until RLS and a verified JWT provider are configured.';

-- Explicit evaluation policy metadata; keeps ranking reproducible and versioned.
CREATE TABLE IF NOT EXISTS public.kte_engine_ranking_policies (
    policy_version text PRIMARY KEY,
    target_definition text NOT NULL,
    primary_metric text NOT NULL,
    evaluation_protocol jsonb NOT NULL,
    certification_gates jsonb NOT NULL,
    tie_break_order jsonb NOT NULL,
    approved boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    approved_at timestamptz,
    CHECK ((approved = false AND approved_at IS NULL) OR (approved = true AND approved_at IS NOT NULL))
);
COMMENT ON TABLE public.kte_engine_ranking_policies IS
'Versioned KTE ranking methodology. A policy cannot be used to publish certified ranks until explicitly approved.';


-- Requires Managed Neon Auth and the Neon Data API's auth.user_id() helper.
-- The Data API was provisioned with add_default_grants=false. Only authenticated
-- users receive SELECT, and RLS restricts rows to explicit engine grants.
ALTER TABLE public.kte_engine_viewer_access ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_viewer_access FORCE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_registry ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_registry FORCE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_snapshots FORCE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_memory_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_memory_items FORCE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_story_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_story_events FORCE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_scores ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_scores FORCE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_rankings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kte_engine_rankings FORCE ROW LEVEL SECURITY;
ALTER VIEW public.kte_engine_ranking_board SET (security_invoker=true);

CREATE POLICY kte_viewer_access_self_read
 ON public.kte_engine_viewer_access FOR SELECT TO authenticated
 USING (principal_id=auth.user_id());
CREATE POLICY kte_engine_registry_viewer_read
 ON public.kte_engine_registry FOR SELECT TO authenticated
 USING (EXISTS (SELECT 1 FROM public.kte_engine_viewer_access a
                WHERE a.engine_id=kte_engine_registry.engine_id
                  AND a.principal_id=auth.user_id()));
CREATE POLICY kte_snapshots_viewer_read
 ON public.kte_engine_snapshots FOR SELECT TO authenticated
 USING (EXISTS (SELECT 1 FROM public.kte_engine_viewer_access a
                WHERE a.engine_id=kte_engine_snapshots.engine_id
                  AND a.principal_id=auth.user_id()));
CREATE POLICY kte_memory_items_viewer_read
 ON public.kte_engine_memory_items FOR SELECT TO authenticated
 USING (EXISTS (SELECT 1 FROM public.kte_engine_viewer_access a
                WHERE a.engine_id=kte_engine_memory_items.engine_id
                  AND a.principal_id=auth.user_id()));
CREATE POLICY kte_story_viewer_read
 ON public.kte_engine_story_events FOR SELECT TO authenticated
 USING (visibility='engine_viewers' AND EXISTS (
   SELECT 1 FROM public.kte_engine_viewer_access a
   WHERE a.engine_id=kte_engine_story_events.engine_id
     AND a.principal_id=auth.user_id()));
CREATE POLICY kte_scores_viewer_read
 ON public.kte_engine_scores FOR SELECT TO authenticated
 USING (EXISTS (SELECT 1 FROM public.kte_engine_viewer_access a
                WHERE a.engine_id=kte_engine_scores.engine_id
                  AND a.principal_id=auth.user_id()));
CREATE POLICY kte_rankings_competition_viewer_read
 ON public.kte_engine_rankings FOR SELECT TO authenticated
 USING (EXISTS (
   SELECT 1 FROM public.kte_engine_viewer_access a
   JOIN public.kte_engine_registry e ON e.engine_id=a.engine_id
   WHERE a.principal_id=auth.user_id()
     AND e.competition_id=kte_engine_rankings.competition_id));

GRANT USAGE ON SCHEMA public TO authenticated;
GRANT SELECT ON public.kte_engine_viewer_access, public.kte_engine_registry,
 public.kte_engine_snapshots, public.kte_engine_memory_items,
 public.kte_engine_story_events, public.kte_engine_scores,
 public.kte_engine_rankings, public.kte_engine_ranking_board TO authenticated;
