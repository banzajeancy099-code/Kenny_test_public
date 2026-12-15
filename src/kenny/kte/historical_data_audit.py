"""Audit temporel des données historiques KTE — seuil officiel de trois heures.

Ce module contrôle les preuves fournies ; il ne collecte aucune source, ne
fabrique aucun timestamp, n'entraîne aucun modèle et n'écrit pas dans Neon.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
import hashlib
import json
from typing import Iterable, Mapping


CUTOFF_HOURS = 3
ALLOWED_ROLES = frozenset({"pre_match_feature", "retrospective_fact", "target_label"})


def parse_aware(value: str | datetime, field: str) -> datetime:
    if isinstance(value, datetime):
        result = value
    else:
        try:
            result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (TypeError, ValueError, AttributeError) as exc:
            raise ValueError(f"{field}_invalid_iso_datetime") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError(f"{field}_must_be_timezone_aware")
    return result


@dataclass(frozen=True, slots=True)
class HistoricalMatch:
    event_id: str
    competition_id: str
    season_id: str
    kickoff_utc: datetime
    competition_kind: str = "league"

    def __post_init__(self) -> None:
        for name in ("event_id", "competition_id", "season_id"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name}_required")
        parse_aware(self.kickoff_utc, "kickoff_utc")
        if self.competition_kind != "league":
            raise ValueError("historical_audit_accepts_league_matches_only")


@dataclass(frozen=True, slots=True)
class HistoricalFeatureEvidence:
    event_id: str
    feature_name: str
    role: str
    source: str
    evidence_ref: str
    available_at: datetime | None
    observed_at: datetime | None
    certified: bool
    source_match_id: str | None = None
    source_match_kickoff_utc: datetime | None = None
    evidence_id: str | None = None

    def __post_init__(self) -> None:
        for name in ("event_id", "feature_name", "source", "evidence_ref"):
            if not getattr(self, name) or not getattr(self, name).strip():
                raise ValueError(f"{name}_required")
        if self.role not in ALLOWED_ROLES:
            raise ValueError("invalid_evidence_role")
        if not self.evidence_id or not self.evidence_id.strip():
            raise ValueError("evidence_id_required")
        if self.available_at is not None:
            parse_aware(self.available_at, "available_at")
        if self.observed_at is not None:
            parse_aware(self.observed_at, "observed_at")
        if self.source_match_kickoff_utc is not None:
            parse_aware(self.source_match_kickoff_utc, "source_match_kickoff_utc")
        if self.role == "retrospective_fact" and (
            not self.source_match_id or self.source_match_kickoff_utc is None
        ):
            raise ValueError("retrospective_fact_requires_source_match_and_kickoff")


@dataclass(frozen=True, slots=True)
class AuditFinding:
    event_id: str
    competition_id: str
    season_id: str
    feature_name: str
    role: str
    source: str
    evidence_ref: str
    cutoff_utc: str
    available_at: str | None
    evidence_id: str | None
    status: str
    reason: str


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def audit_historical_data(
    matches: Iterable[HistoricalMatch],
    evidence: Iterable[HistoricalFeatureEvidence],
    *,
    cutoff_hours: int = CUTOFF_HOURS,
    expected_features: Iterable[str] = (),
) -> dict:
    """Audite chaque preuve au niveau match/variable/source avec une règle fail-closed.

    pre_match_feature et retrospective_fact doivent être certifiés et disponibles
    au plus tard à kickoff - 3h. Une retrospective_fact doit provenir d'un match
    antérieur au match cible. target_label est isolé des variables d'entrée et
    peut être publié après le match ; il ne devient jamais un prédicteur.
    """
    if cutoff_hours <= 0:
        raise ValueError("cutoff_hours_must_be_positive")
    match_map: dict[str, HistoricalMatch] = {}
    for match in matches:
        if match.event_id in match_map:
            raise ValueError("duplicate_match_event_id")
        match_map[match.event_id] = match
    if not match_map:
        raise ValueError("matches_required")

    evidence_rows = list(evidence)
    seen: set[tuple[str, str, str, str]] = set()
    seen_ids: set[str] = set()
    by_key: dict[tuple[str, str], list[HistoricalFeatureEvidence]] = defaultdict(list)
    for item in evidence_rows:
        if item.evidence_id in seen_ids:
            raise ValueError(f"duplicate_evidence_id:{item.evidence_id}")
        seen_ids.add(item.evidence_id)
        if item.event_id not in match_map:
            raise ValueError(f"evidence_references_unknown_event:{item.event_id}")
        key = (item.event_id, item.feature_name, item.role, item.source)
        if key in seen:
            raise ValueError("duplicate_match_feature_role_source_evidence")
        seen.add(key)
        by_key[(item.event_id, item.feature_name)].append(item)

    findings: list[AuditFinding] = []
    feature_names = sorted(set(expected_features) | {item.feature_name for item in evidence_rows})
    for match in sorted(match_map.values(), key=lambda x: (x.kickoff_utc, x.event_id)):
        cutoff = match.kickoff_utc - timedelta(hours=cutoff_hours)
        for feature in feature_names:
            proofs = by_key.get((match.event_id, feature), [])
            if not proofs:
                findings.append(AuditFinding(
                    match.event_id, match.competition_id, match.season_id, feature,
                    "pre_match_feature", "", "", cutoff.isoformat(), None, None,
                    "QUARANTINED", "missing_evidence",
                ))
                continue
            for proof in proofs:
                status, reason = "ACCEPTED_FOR_REVIEW", "within_three_hour_cutoff"
                if not proof.certified:
                    status, reason = "QUARANTINED", "evidence_not_certified"
                elif proof.role == "target_label":
                    if proof.available_at is None:
                        status, reason = "QUARANTINED", "label_availability_timestamp_missing"
                    elif proof.observed_at is None:
                        status, reason = "QUARANTINED", "label_observation_timestamp_missing"
                    elif proof.observed_at > proof.available_at:
                        status, reason = "QUARANTINED", "observed_after_available_timestamp"
                    else:
                        status, reason = "LABEL_ONLY", "post_match_target_never_a_feature"
                elif proof.available_at is None:
                    status, reason = "QUARANTINED", "availability_timestamp_missing"
                elif proof.observed_at is None:
                    status, reason = "QUARANTINED", "observation_timestamp_missing"
                elif proof.observed_at > proof.available_at:
                    status, reason = "QUARANTINED", "observed_after_available_timestamp"
                elif proof.available_at > cutoff:
                    status, reason = "QUARANTINED", "published_after_three_hour_cutoff"
                elif proof.role == "retrospective_fact":
                    if proof.source_match_kickoff_utc >= match.kickoff_utc:
                        status, reason = "QUARANTINED", "source_match_not_prior_to_target_match"
                    elif proof.source_match_id == match.event_id:
                        status, reason = "QUARANTINED", "target_match_cannot_be_its_own_history"
                findings.append(AuditFinding(
                    match.event_id, match.competition_id, match.season_id,
                    proof.feature_name, proof.role, proof.source, proof.evidence_ref,
                    cutoff.isoformat(), _iso(proof.available_at), proof.evidence_id,
                    status, reason,
                ))

    counts = Counter(item.status for item in findings)
    per_feature: dict[str, dict] = {}
    for name in sorted({item.feature_name for item in findings}):
        items = [item for item in findings if item.feature_name == name]
        per_feature[name] = {
            "findings": len(items),
            "accepted_for_review": sum(x.status == "ACCEPTED_FOR_REVIEW" for x in items),
            "label_only": sum(x.status == "LABEL_ONLY" for x in items),
            "quarantined": sum(x.status == "QUARANTINED" for x in items),
            "reasons": dict(sorted(Counter(x.reason for x in items).items())),
        }

    serialized = [asdict(item) for item in findings]
    payload = {
        "policy": {
            "cutoff_hours": cutoff_hours,
            "formula": "cutoff_utc = kickoff_utc - 3 hours",
            "pre_match_rule": "available_at <= cutoff_utc",
            "historical_rule": "source match kickoff must precede target kickoff",
            "post_match_rule": "target_label is label-only and never an input feature",
            "unknown_timestamp_rule": "quarantine; never infer or impute availability",
        },
        "status": (
            "QUARANTINE_REQUIRED"
            if counts["QUARANTINED"] else "AUDIT_PASS_PENDING_SOURCE_REFERENCE_REVIEW"
        ),
        "matches": len(match_map),
        "evidence_records": len(evidence_rows),
        "findings": len(findings),
        "status_counts": dict(sorted(counts.items())),
        "per_feature": per_feature,
        "source_references_independently_verified": False,
        "training_started": False,
        "model_fit_performed": False,
        "neon_written": False,
        "findings_detail": serialized,
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    payload["report_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return payload


def load_audit_inputs(matches_path, evidence_path):
    """Charge les fichiers CSV/JSON utilisés par le CLI, sans altérer les originaux."""
    import csv
    from pathlib import Path

    with Path(matches_path).open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    matches = [
        HistoricalMatch(
            event_id=row["event_id"],
            competition_id=row.get("competition_id") or row.get("league") or "competition_unspecified",
            season_id=row["season_id"],
            kickoff_utc=parse_aware(row["kickoff_utc"], "kickoff_utc"),
            competition_kind=row.get("competition_kind") or "league",
        )
        for row in rows
    ]
    raw = json.loads(Path(evidence_path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or raw.get("schema_version") != 1:
        raise ValueError("unsupported_evidence_registry_schema_version")
    if not isinstance(raw.get("expected_features"), list) or not isinstance(raw.get("evidence"), list):
        raise ValueError("canonical_evidence_registry_requires_expected_features_and_evidence_lists")
    if len(raw["expected_features"]) != len(set(raw["expected_features"])):
        raise ValueError("evidence_expected_features_must_be_unique")
    proofs = []
    for item in raw.get("evidence", []):
        proofs.append(HistoricalFeatureEvidence(
            event_id=item["event_id"],
            feature_name=item["feature_name"],
            role=item["role"],
            source=item["source"],
            evidence_ref=item["evidence_ref"],
            available_at=parse_aware(item["available_at"], "available_at") if item.get("available_at") else None,
            observed_at=parse_aware(item["observed_at"], "observed_at") if item.get("observed_at") else None,
            certified=item.get("certified") is True,
            source_match_id=item.get("source_match_id"),
            source_match_kickoff_utc=parse_aware(item["source_match_kickoff_utc"], "source_match_kickoff_utc") if item.get("source_match_kickoff_utc") else None,
            evidence_id=item.get("evidence_id"),
        ))
    return matches, proofs
