"""Reserved for the learner's provider-specific LAB-001 implementation."""

from wms_agent_lab.evidence import TaskEvidence
from wms_agent_lab.model import Assessment


class RealModelClient:
    def assess(self, evidence: TaskEvidence) -> Assessment:
        raise NotImplementedError("Implement the real model request in LAB-001.")
