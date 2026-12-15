"""Adaptateurs stricts vers les cinq mémoires longitudinales KTE.

Les adaptateurs ne collectent ni ne certifient les sources : ils exigent une
provenance fournie par l'auditeur et conservent les périmètres/saisons/phases.
Aucun accès réseau, stockage externe, Neon ou entraînement prédictif.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import isfinite
from typing import Sequence

from .knowledge_engine import KnowledgeObservation
from .longitudinal_engines import Provenance, admissible_before

HISTORICAL_SEASONS = ("2023/24", "2024/25", "2025/26")
CURRENT_SEASON = "2026/27"


@dataclass(frozen=True, slots=True)
class SeasonProgress:
    """Progression d'une compétition dans une saison, calculée sur son calendrier."""
    season_id: str
    season_order: int
    completed_league_matches: int
    scheduled_league_matches: int

    def __post_init__(self) -> None:
        if not self.season_id.strip():
            raise ValueError("season_id_required")
        if self.season_order < 0 or self.completed_league_matches < 0:
            raise ValueError("invalid_season_progress")
        if self.scheduled_league_matches <= 0:
            raise ValueError("scheduled_league_matches_must_be_positive")
        if self.completed_league_matches > self.scheduled_league_matches:
            raise ValueError("completed_matches_exceed_schedule")


def season_phase(completed: int, scheduled: int) -> int:
    """Six phases KTE : [0,10), [10,25), [25,50), [50,65), [65,90), [90,100]."""
    if scheduled <= 0 or completed < 0 or completed > scheduled:
        raise ValueError("invalid_season_progress")
    ratio = completed / scheduled
    if ratio < 0.10:
        return 1
    if ratio < 0.25:
        return 2
    if ratio < 0.50:
        return 3
    if ratio < 0.65:
        return 4
    if ratio < 0.90:
        return 5
    return 6


@dataclass(frozen=True, slots=True)
class MemoryFact:
    """Fait normalisé par un adaptateur métier, avec provenance explicite."""
    observation_id: str
    competition_id: str
    layer: str
    entity_id: str
    dimension: str
    season_id: str
    season_order: int
    value: float | int | str
    provenance: Provenance
    phase: int | None = None

    def __post_init__(self) -> None:
        for name in ("observation_id", "competition_id", "layer", "entity_id",
                     "dimension", "season_id"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name}_required")
        if self.layer not in {"championship", "club", "mercato", "player"}:
            raise ValueError("unsupported_memory_layer")
        if self.season_order < 0:
            raise ValueError("season_order_must_be_nonnegative")
        if self.phase is not None and self.phase not in range(1, 7):
            raise ValueError("phase_must_be_between_1_and_6")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float, str)):
            raise ValueError("unsupported_memory_value")
        if isinstance(self.value, float) and not isfinite(self.value):
            raise ValueError("memory_value_must_be_finite")
        if isinstance(self.value, str) and not self.value.strip():
            raise ValueError("memory_value_required")


def adapt_memory_facts(
    facts: Sequence[MemoryFact], decision_time: datetime
) -> tuple[KnowledgeObservation, ...]:
    """Convertit les faits certifiés en observations du moteur longitudinal.

    2023/24–2025/26 constituent l'historique. 2026/27 est admise uniquement
    comme suivi courant distinct ; les deux groupes ne sont jamais mélangés.
    Les observations non certifiées/tardives sont ignorées ici et seront
    comptabilisées comme rejetées si elles sont passées directement au moteur.
    """
    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")
    seen: set[str] = set()
    output: list[KnowledgeObservation] = []
    for fact in facts:
        if fact.observation_id in seen:
            raise ValueError("duplicate_observation_id")
        seen.add(fact.observation_id)
        if not admissible_before(fact.provenance, decision_time):
            continue
        if fact.layer == "championship" and fact.phase is None:
            raise ValueError("championship_fact_requires_one_of_six_phases")
        # Le moteur général conserve l'identifiant de saison. Le rapport de
        # couches peut ainsi isoler 2026/27 sans contaminer les saisons apprises.
        scope_type = "championship" if fact.layer == "championship" else (
            "player" if fact.layer == "player" else "club"
        )
        scope_id = fact.competition_id if scope_type == "championship" else fact.entity_id
        output.append(KnowledgeObservation(
            fact.observation_id, fact.competition_id, scope_type, scope_id,
            f"{fact.layer}.{fact.dimension}", fact.season_id, fact.season_order,
            fact.value, fact.provenance, fact.phase,
        ))
    return tuple(output)


def assert_season_track(season_id: str, track: str) -> None:
    """Empêche les erreurs de périmètre entre mémoire historique et suivi courant."""
    if track == "historical" and season_id not in HISTORICAL_SEASONS:
        raise ValueError("season_not_in_historical_training_window")
    if track == "current" and season_id != CURRENT_SEASON:
        raise ValueError("current_tracking_requires_2026_27")
    if track not in {"historical", "current"}:
        raise ValueError("invalid_season_track")



def build_championship_phase_facts(
    observations: Sequence[object],
    fixture_calendar: Sequence[object],
    decision_time: datetime,
    *,
    schedule_provenance: Provenance,
    expected_fixture_count: int,
    minimum_matches_per_phase: int = 3,
) -> tuple[MemoryFact, ...]:
    """Construit les tendances d'un championnat dans les six phases.

    Le calendrier complet doit être fourni et certifié séparément. Les matchs
    sont classés par ordre de coup d'envoi ; les coups d'envoi simultanés
    partagent la position médiane du groupe. Seuls les résultats finaux
    certifiés et publiés avant decision_time alimentent les agrégats.
    Les phases sous-documentées sont omises, jamais complétées artificiellement.
    """
    from .longitudinal_engines import LeagueMatchObservation
    from kenny.domain.models import CompetitionKind, Match

    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")
    if not admissible_before(schedule_provenance, decision_time):
        raise ValueError("fixture_calendar_not_certified_before_decision")
    if expected_fixture_count <= 0 or minimum_matches_per_phase <= 0:
        raise ValueError("invalid_championship_phase_thresholds")
    if len(fixture_calendar) != expected_fixture_count:
        raise ValueError("fixture_calendar_count_mismatch")
    if not fixture_calendar:
        raise ValueError("fixture_calendar_required")
    if any(not isinstance(item, Match) for item in fixture_calendar):
        raise ValueError("fixture_calendar_requires_domain_matches")

    competitions = {item.competition_id for item in fixture_calendar}
    seasons = {item.season_id for item in fixture_calendar}
    if len(competitions) != 1 or len(seasons) != 1:
        raise ValueError("fixture_calendar_must_be_one_competition_and_season")
    if any(item.competition_kind is not CompetitionKind.LEAGUE for item in fixture_calendar):
        raise ValueError("fixture_calendar_must_contain_league_matches_only")
    fixture_ids = [item.match_id for item in fixture_calendar]
    if len(fixture_ids) != len(set(fixture_ids)):
        raise ValueError("duplicate_fixture_id")

    competition_id = next(iter(competitions))
    season_id = next(iter(seasons))
    if season_id not in HISTORICAL_SEASONS and season_id != CURRENT_SEASON:
        raise ValueError("unsupported_kte_season")
    ordered = sorted(fixture_calendar, key=lambda item: (item.kickoff, item.match_id))
    phase_by_id: dict[str, int] = {}
    by_kickoff: dict[datetime, list[object]] = {}
    for fixture in ordered:
        by_kickoff.setdefault(fixture.kickoff, []).append(fixture)
    index = 0
    for kickoff in sorted(by_kickoff):
        group = by_kickoff[kickoff]
        midpoint = index + (len(group) - 1) / 2
        phase = season_phase(int(midpoint), expected_fixture_count)
        for fixture in group:
            phase_by_id[fixture.match_id] = phase
        index += len(group)

    seen: set[str] = set()
    groups: dict[int, list[LeagueMatchObservation]] = {phase: [] for phase in range(1, 7)}
    kickoff_by_id = {item.match_id: item.kickoff for item in fixture_calendar}
    for item in observations:
        if not isinstance(item, LeagueMatchObservation):
            raise ValueError("championship_observations_require_league_match_observation")
        if item.match_id in seen:
            raise ValueError("duplicate_championship_observation")
        seen.add(item.match_id)
        if item.competition_id != competition_id or item.season_id != season_id:
            raise ValueError("championship_observation_scope_mismatch")
        if item.match_id not in phase_by_id:
            raise ValueError("observation_not_in_certified_fixture_calendar")
        if item.kickoff != kickoff_by_id[item.match_id]:
            raise ValueError("observation_kickoff_differs_from_fixture_calendar")
        if item.kickoff >= decision_time:
            continue
        if admissible_before(item.provenance, decision_time):
            groups[phase_by_id[item.match_id]].append(item)

    facts: list[MemoryFact] = []
    metrics = {
        "home_win_rate": lambda rows: sum(x.home_goals > x.away_goals for x in rows) / len(rows),
        "draw_rate": lambda rows: sum(x.home_goals == x.away_goals for x in rows) / len(rows),
        "away_win_rate": lambda rows: sum(x.home_goals < x.away_goals for x in rows) / len(rows),
        "goals_per_match": lambda rows: sum(x.home_goals + x.away_goals for x in rows) / len(rows),
        "home_goals_per_match": lambda rows: sum(x.home_goals for x in rows) / len(rows),
        "away_goals_per_match": lambda rows: sum(x.away_goals for x in rows) / len(rows),
        "btts_frequency": lambda rows: sum(x.home_goals > 0 and x.away_goals > 0 for x in rows) / len(rows),
        "over_2_5_frequency": lambda rows: sum(x.home_goals + x.away_goals >= 3 for x in rows) / len(rows),
        "under_2_5_frequency": lambda rows: sum(x.home_goals + x.away_goals < 3 for x in rows) / len(rows),
    }
    for phase, rows in sorted(groups.items()):
        if len(rows) < minimum_matches_per_phase:
            continue
        latest_observed = max(x.provenance.observed_at for x in rows)
        latest_available = max(x.provenance.available_at for x in rows)
        aggregate_provenance = Provenance(
            source="kte_certified_championship_phase_aggregate:" + ",".join(sorted(x.match_id for x in rows)),
            observed_at=latest_observed,
            available_at=max(latest_available, schedule_provenance.available_at),
            certified=True,
            definition_version="championship-phase-v1",
        )
        for dimension, calculate in metrics.items():
            value = float(calculate(rows))
            facts.append(MemoryFact(
                observation_id=f"{competition_id}:{season_id}:phase-{phase}:{dimension}",
                competition_id=competition_id,
                layer="championship",
                entity_id=competition_id,
                dimension=dimension,
                season_id=season_id,
                season_order=HISTORICAL_SEASONS.index(season_id) if season_id in HISTORICAL_SEASONS else 3,
                value=value,
                provenance=aggregate_provenance,
                phase=phase,
            ))
        facts.append(MemoryFact(
            observation_id=f"{competition_id}:{season_id}:phase-{phase}:matches_observed",
            competition_id=competition_id,
            layer="championship",
            entity_id=competition_id,
            dimension="matches_observed",
            season_id=season_id,
            season_order=HISTORICAL_SEASONS.index(season_id) if season_id in HISTORICAL_SEASONS else 3,
            value=len(rows),
            provenance=aggregate_provenance,
            phase=phase,
        ))
    return tuple(facts)


def build_club_season_facts(
    snapshots: Sequence[object],
    decision_time: datetime,
) -> tuple[MemoryFact, ...]:
    """Adapte les bilans certifiés d'un club à la mémoire de connaissances.

    Les trois saisons historiques partagent des dimensions `club.*` pour
    permettre les comparaisons 2023/24 -> 2024/25 -> 2025/26.
    2026/27 utilise exclusivement `current_tracking.*` : elle reste visible
    dans le snapshot de connaissances, mais ne produit aucun delta avec
    l'historique. Les valeurs nulles restent absentes.
    """
    from .club_longitudinal_memory import ClubSeasonSnapshot

    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")
    seen: set[tuple[str, str, str]] = set()
    facts: list[MemoryFact] = []
    for row in snapshots:
        if not isinstance(row, ClubSeasonSnapshot):
            raise ValueError("club_memory_requires_club_season_snapshot")
        if row.season_id not in HISTORICAL_SEASONS and row.season_id != CURRENT_SEASON:
            raise ValueError("unsupported_kte_season")
        key = (row.competition_id, row.club_id, row.season_id)
        if key in seen:
            raise ValueError("duplicate_club_competition_season")
        seen.add(key)
        if row.season_order != (
            HISTORICAL_SEASONS.index(row.season_id)
            if row.season_id in HISTORICAL_SEASONS else 3
        ):
            raise ValueError("club_season_order_mismatch")
        if not admissible_before(row.provenance, decision_time):
            continue

        prefix = "" if row.season_id in HISTORICAL_SEASONS else "current_tracking"
        metrics: dict[str, float | int | None] = {
            "matches_played": row.matches_played,
            "points_total": row.points,
            "points_per_match": (
                None if row.points is None or row.matches_played == 0
                else row.points / row.matches_played
            ),
            "goals_for_total": row.goals_for,
            "goals_against_total": row.goals_against,
            "goals_for_per_match": (
                None if row.goals_for is None or row.matches_played == 0
                else row.goals_for / row.matches_played
            ),
            "goals_against_per_match": (
                None if row.goals_against is None or row.matches_played == 0
                else row.goals_against / row.matches_played
            ),
            "league_position": row.league_position,
        }
        for metric, value in metrics.items():
            if value is None:
                continue
            facts.append(MemoryFact(
                observation_id=(
                    f"club:{row.competition_id}:{row.club_id}:"
                    f"{row.season_id}:{metric}"
                ),
                competition_id=row.competition_id,
                layer="club",
                entity_id=row.club_id,
                dimension=f"{prefix}.{metric}" if prefix else metric,
                season_id=row.season_id,
                season_order=row.season_order,
                value=value,
                provenance=row.provenance,
            ))
    return tuple(facts)


def build_club_evolution_facts(
    reports: Sequence[object],
    decision_time: datetime,
    *,
    role_matches: Sequence[object] = (),
    player_matches: Sequence[object] = (),
    transfers: Sequence[object] = (),
    transfer_reports: Sequence[object] = (),
    club_matches: Sequence[object] = (),
    tactical_observations: Sequence[object] = (),
    league_fixture_provenance: dict[str, Provenance] | None = None,
) -> tuple[MemoryFact, ...]:
    """Relie les six familles de preuves de club à la mémoire longitudinale.

    Les faits sont émis seulement avec provenance certifiée disponible avant
    decision_time. Les joueurs restent dans leur scope joueur ; les faits de
    club/mercato/tactique restent dans le scope club. 2026/27 est préfixée
    current_tracking et ne peut pas générer de delta avec l'historique.
    Les transferts ne reçoivent une saison que si les matchs post-mouvement
    certifiés identifient une seule saison ; l'impact chiffré reste dans le
    moteur dédié de fenêtres avant/après.
    """
    from .club_evolution import ClubEvolutionReport, FinancialFact, PlayerRoleMatch
    from .longitudinal_engines import PlayerMatchContribution, TransferEvent
    from .tactical_behavior import TacticalBehaviorObservation

    if decision_time.tzinfo is None or decision_time.utcoffset() is None:
        raise ValueError("decision_time_must_be_timezone_aware")
    fixture_provenance = league_fixture_provenance or {}
    facts: list[MemoryFact] = []
    seen: set[str] = set()

    def track(season_id: str) -> tuple[int, str]:
        if season_id in HISTORICAL_SEASONS:
            return HISTORICAL_SEASONS.index(season_id), ""
        if season_id == CURRENT_SEASON:
            return 3, "current_tracking."
        raise ValueError("unsupported_kte_season")

    def emit(
        *, competition_id: str, layer: str, entity_id: str, dimension: str,
        season_id: str, value: float | int | str, provenance: Provenance,
        evidence_key: str, phase: int | None = None,
    ) -> None:
        order, prefix = track(season_id)
        if not admissible_before(provenance, decision_time):
            return
        observation_id = (
            f"club-evidence:{competition_id}:{entity_id}:{season_id}:"
            f"{layer}:{dimension}:{evidence_key}"
        )
        if observation_id in seen:
            raise ValueError("duplicate_club_evolution_evidence")
        seen.add(observation_id)
        facts.append(MemoryFact(
            observation_id, competition_id, layer, entity_id,
            f"{prefix}{dimension}", season_id, order, value, provenance, phase
        ))

    def aggregate_provenance(rows: Sequence[object], source_tag: str) -> Provenance | None:
        accepted = [
            row.provenance for row in rows
            if hasattr(row, "provenance") and admissible_before(row.provenance, decision_time)
        ]
        if not accepted:
            return None
        return Provenance(
            source=source_tag + ":" + ",".join(sorted({p.source for p in accepted})),
            observed_at=max(p.observed_at for p in accepted),
            available_at=max(p.available_at for p in accepted),
            certified=True,
            definition_version="kte-club-evidence-v1",
        )

    for report in reports:
        if not isinstance(report, ClubEvolutionReport):
            raise ValueError("club_evolution_requires_certified_report")
        order, _ = track(report.season_id)
        if not report.competition_id.strip() or not report.club_id.strip():
            raise ValueError("club_report_scope_required")

        for row in report.coaches:
            emit(competition_id=report.competition_id, layer="club",
                 entity_id=report.club_id, dimension="staff.coach_tenure",
                 season_id=report.season_id, value=row.coach_id,
                 provenance=row.provenance, evidence_key=f"coach:{row.coach_id}:{row.started_at.isoformat()}")

        for row in report.absences:
            emit(competition_id=report.competition_id, layer="club",
                 entity_id=report.club_id, dimension=f"availability.absence.{row.category}",
                 season_id=report.season_id, value=1, provenance=row.provenance,
                 evidence_key=f"absence:{row.player_id}:{row.starts_at.isoformat()}")

        for depth in report.squad_depth:
            provenance = fixture_provenance.get(depth.match_id)
            if provenance is None:
                continue
            for metric, value in (
                ("squad.registered_players", depth.registered_players),
                ("squad.available_players", depth.available_players),
                ("squad.unavailable_players", depth.unavailable_players),
            ):
                emit(competition_id=report.competition_id, layer="club",
                     entity_id=report.club_id, dimension=metric,
                     season_id=report.season_id, value=value, provenance=provenance,
                     evidence_key=f"{depth.match_id}:{metric}")

        for fact in report.financial_summaries:
            for financial in fact.facts:
                emit(competition_id=report.competition_id, layer="club",
                     entity_id=report.club_id,
                     dimension=f"finance.{financial.fact_type}.{financial.currency}",
                     season_id=report.season_id, value=financial.amount,
                     provenance=financial.provenance,
                     evidence_key=f"{financial.document_reference}:{financial.effective_at.isoformat()}")

    # Les rôles sont agrégés par joueur, rôle, saison et compétition.
    role_groups: dict[tuple[str, str, str, str, str], list[PlayerRoleMatch]] = {}
    for row in role_matches:
        if not isinstance(row, PlayerRoleMatch):
            raise ValueError("role_memory_requires_player_role_match")
        if row.competition_kind != "league" or row.kickoff >= decision_time:
            continue
        if not admissible_before(row.provenance, decision_time):
            continue
        if row.season_id not in HISTORICAL_SEASONS and row.season_id != CURRENT_SEASON:
            continue
        key = (row.competition_id, row.season_id, row.club_id, row.player_id, row.role)
        role_groups.setdefault(key, []).append(row)
    for (competition, season, club, player, role), rows in sorted(role_groups.items()):
        provenance = aggregate_provenance(rows, "kte_player_role_aggregate")
        if provenance is None:
            continue
        emit(competition_id=competition, layer="player", entity_id=player,
             dimension=f"role.{role}.minutes", season_id=season,
             value=sum(row.minutes for row in rows), provenance=provenance,
             evidence_key=f"{club}:{role}:minutes")
        emit(competition_id=competition, layer="player", entity_id=player,
             dimension=f"role.{role}.starts", season_id=season,
             value=sum(row.started for row in rows), provenance=provenance,
             evidence_key=f"{club}:{role}:starts")

    # Contributions : xG/xA restent séparés par fournisseur.
    contribution_groups: dict[tuple[str, str, str, str], list[PlayerMatchContribution]] = {}
    for row in player_matches:
        if not isinstance(row, PlayerMatchContribution):
            raise ValueError("player_memory_requires_player_match_contribution")
        if (row.competition_kind != "league" or not row.competition_id or not row.season_id
                or row.kickoff >= decision_time or not admissible_before(row.provenance, decision_time)):
            continue
        if row.season_id not in HISTORICAL_SEASONS and row.season_id != CURRENT_SEASON:
            continue
        key = (row.competition_id, row.season_id, row.club_id, row.player_id)
        contribution_groups.setdefault(key, []).append(row)
    for (competition, season, club, player), rows in sorted(contribution_groups.items()):
        provenance = aggregate_provenance(rows, "kte_player_contribution_aggregate")
        if provenance is None:
            continue
        metrics: dict[str, int | None] = {
            "matches": len({row.match_id for row in rows}),
            "minutes": sum(row.minutes for row in rows),
            "goals": sum(row.goals for row in rows),
            "assists": sum(row.assists for row in rows),
            "shots": None if any(row.shots is None for row in rows) else sum(row.shots for row in rows),
            "key_passes": None if any(row.key_passes is None for row in rows) else sum(row.key_passes for row in rows),
            "chances_created": None if any(row.chances_created is None for row in rows) else sum(row.chances_created for row in rows),
            "duels_won": None if any(row.duels_won is None for row in rows) else sum(row.duels_won for row in rows),
        }
        for metric, value in metrics.items():
            if value is not None:
                emit(competition_id=competition, layer="player", entity_id=player,
                     dimension=f"contribution.{metric}", season_id=season,
                     value=value, provenance=provenance, evidence_key=f"{club}:{metric}")
        for field, provider_field in (("xg", "xg_provider"), ("xa", "xa_provider")):
            totals: dict[str, float] = {}
            for row in rows:
                value, provider = getattr(row, field), getattr(row, provider_field)
                if value is not None and provider:
                    totals[provider] = totals.get(provider, 0.0) + value
            for provider, value in sorted(totals.items()):
                emit(competition_id=competition, layer="player", entity_id=player,
                     dimension=f"contribution.{field}.{provider}", season_id=season,
                     value=value, provenance=provenance, evidence_key=f"{club}:{field}:{provider}")

    # Mercato : le mouvement est mémorisé, mais l'impact chiffré reste
    # réservé aux fenêtres certifiées du moteur transfer_impact.
    for event in transfers:
        if not isinstance(event, TransferEvent):
            raise ValueError("transfer_memory_requires_transfer_event")
        if event.effective_at > decision_time or not admissible_before(event.provenance, decision_time):
            continue
        after_rows = [
            row for row in player_matches
            if isinstance(row, PlayerMatchContribution) and row.player_id == event.player_id
            and row.club_id == event.to_club_id and row.kickoff >= event.effective_at
            and row.kickoff < decision_time and row.competition_kind == "league"
            and row.competition_id and row.season_id
            and admissible_before(row.provenance, decision_time)
        ]
        seasons = sorted({row.season_id for row in after_rows})
        if len(seasons) != 1:
            continue
        season = seasons[0]
        emit(competition_id=after_rows[0].competition_id, layer="mercato",
             entity_id=event.to_club_id, dimension="transfer.recorded",
             season_id=season, value=f"{event.player_id}:{event.event_type}",
             provenance=event.provenance,
             evidence_key=f"{event.player_id}:{event.effective_at.isoformat()}")

    # Impact après transfert : réutilise les rapports de fenêtres comparables
    # du moteur dédié. On n'émet pas de valeur si les preuves couvrent plusieurs
    # saisons, afin de ne pas fabriquer une saison de rattachement.
    from .transfer_impact import TransferImpactReport, ClubPerformanceObservation
    for impact in transfer_reports:
        if not isinstance(impact, TransferImpactReport):
            raise ValueError("transfer_memory_requires_transfer_impact_report")
        event = next((item for item in transfers
                      if isinstance(item, TransferEvent)
                      and item.player_id == impact.player_id
                      and item.to_club_id == impact.to_club_id
                      and item.effective_at == impact.effective_at), None)
        if event is None or impact.competition_id is None:
            continue
        before_player_rows = [
            row for row in player_matches
            if isinstance(row, PlayerMatchContribution)
            and row.player_id == impact.player_id and row.club_id == impact.from_club_id
            and row.competition_id == impact.competition_id and row.kickoff < impact.effective_at
            and row.competition_kind == "league" and admissible_before(row.provenance, decision_time)
        ]
        after_player_rows = [
            row for row in player_matches
            if isinstance(row, PlayerMatchContribution)
            and row.player_id == impact.player_id and row.club_id == impact.to_club_id
            and row.competition_id == impact.competition_id and row.kickoff >= impact.effective_at
            and row.kickoff < decision_time and row.competition_kind == "league"
            and admissible_before(row.provenance, decision_time)
        ]
        before_club_rows = [
            row for row in club_matches
            if isinstance(row, ClubPerformanceObservation)
            and row.club_id == impact.to_club_id and row.competition_id == impact.competition_id
            and row.kickoff < impact.effective_at and row.competition_kind == "league"
            and admissible_before(row.provenance, decision_time)
        ]
        after_club_rows = [
            row for row in club_matches
            if isinstance(row, ClubPerformanceObservation)
            and row.club_id == impact.to_club_id and row.competition_id == impact.competition_id
            and row.kickoff >= impact.effective_at and row.kickoff < decision_time
            and row.competition_kind == "league" and admissible_before(row.provenance, decision_time)
        ]
        all_support = before_player_rows + after_player_rows + before_club_rows + after_club_rows
        seasons = {row.season_id for row in all_support if row.season_id in HISTORICAL_SEASONS or row.season_id == CURRENT_SEASON}
        if len(seasons) != 1:
            continue
        season = next(iter(seasons))
        provenance = aggregate_provenance([event, *all_support], "kte_certified_transfer_impact")
        if provenance is None:
            continue
        if impact.player_status == "comparable_windows_available" and impact.player_before and impact.player_after:
            for metric, before_value, after_value in (
                ("minutes", impact.player_before.minutes, impact.player_after.minutes),
                ("goals", impact.player_before.goals, impact.player_after.goals),
                ("assists", impact.player_before.assists, impact.player_after.assists),
            ):
                emit(competition_id=impact.competition_id, layer="player",
                     entity_id=impact.player_id, dimension=f"transfer_impact.{metric}.before",
                     season_id=season, value=before_value, provenance=provenance,
                     evidence_key=f"{impact.to_club_id}:{impact.effective_at.isoformat()}:{metric}:before")
                emit(competition_id=impact.competition_id, layer="player",
                     entity_id=impact.player_id, dimension=f"transfer_impact.{metric}.after",
                     season_id=season, value=after_value, provenance=provenance,
                     evidence_key=f"{impact.to_club_id}:{impact.effective_at.isoformat()}:{metric}:after")
        if impact.club_status == "comparable_windows_available" and impact.club_before and impact.club_after:
            before_value = impact.club_before.points_per_match
            after_value = impact.club_after.points_per_match
            if before_value is not None and after_value is not None:
                for metric, value in (
                    ("points_per_match.before", before_value),
                    ("points_per_match.after", after_value),
                    ("points_per_match.delta", after_value - before_value),
                ):
                    emit(competition_id=impact.competition_id, layer="mercato",
                         entity_id=impact.to_club_id, dimension=f"transfer_impact.club.{metric}",
                         season_id=season, value=value, provenance=provenance,
                         evidence_key=f"{impact.player_id}:{impact.effective_at.isoformat()}:{metric}")

    # Tactique : uniquement les observations admises, par saison et club.
    tactical_groups: dict[tuple[str, str, str, str], list[TacticalBehaviorObservation]] = {}
    for row in tactical_observations:
        if not isinstance(row, TacticalBehaviorObservation):
            raise ValueError("tactical_memory_requires_tactical_behavior_observation")
        if row.kickoff >= decision_time or not admissible_before(row.provenance, decision_time):
            continue
        if row.season_id not in HISTORICAL_SEASONS and row.season_id != CURRENT_SEASON:
            continue
        key = (row.competition_id, row.season_id, row.club_id, row.behavior)
        tactical_groups.setdefault(key, []).append(row)
    for (competition, season, club, behavior), rows in sorted(tactical_groups.items()):
        provenance = aggregate_provenance(rows, "kte_tactical_behavior_aggregate")
        if provenance is None:
            continue
        emit(competition_id=competition, layer="club",
             entity_id=club, dimension=f"tactics.behavior.{behavior}",
             season_id=season, value=len({row.match_id for row in rows}),
             provenance=provenance, evidence_key=behavior)

    return tuple(facts)
