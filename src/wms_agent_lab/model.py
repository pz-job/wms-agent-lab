"""Replaceable model boundary and deterministic demonstration implementation."""

from dataclasses import dataclass
from typing import Literal, Protocol

from .evidence import TaskEvidence


@dataclass(frozen=True)
class Assessment:
    status: Literal["SUSPECTED", "UNKNOWN"]
    suspected_root_cause: str | None
    inference: str | None
    evidence_ids: tuple[str, ...]


class ModelClient(Protocol):
    def assess(self, evidence: TaskEvidence) -> Assessment: ...


class MockModelClient:
    """Exercise the report contract using only observable fixture evidence."""

    def assess(self, evidence: TaskEvidence) -> Assessment:
        downstream = tuple(
            row for row in evidence.records if row.source == "sqlite.downstream"
        )
        if evidence.missing_downstream_attempts:
            return Assessment("UNKNOWN", None, None, ())

        results = {row.observation for row in downstream}
        evidence_ids = tuple(row.evidence_id for row in downstream)
        if results == {"RATE_LIMITED"}:
            return Assessment(
                "SUSPECTED", "DEPENDENCY_RATE_LIMIT",
                "Downstream responses suggest dependency throttling.", evidence_ids,
            )
        if results == {"INVALID_STATE"}:
            return Assessment(
                "SUSPECTED", "BUSINESS_PRECONDITION",
                "Downstream responses suggest an unmet business precondition.",
                evidence_ids,
            )
        return Assessment("UNKNOWN", None, None, evidence_ids)
