"""Reserved for the learner's provider-specific LAB-001 implementation."""

from wms_agent_lab.evidence import TaskEvidence
from wms_agent_lab.model import Assessment


class RealModelClient:
    def assess(self, evidence: TaskEvidence) -> Assessment:
        # 这个方法故意留空，供你选择 SDK 后亲手实现真实请求。
        raise NotImplementedError("Implement the real model request in LAB-001.")
