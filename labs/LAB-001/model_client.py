"""Reserved for the learner's provider-specific LAB-001 implementation."""

from wms_agent_lab.evidence import TaskEvidence
from wms_agent_lab.model import Assessment


class RealModelClient:
    """预留给 LAB-001 的真实模型适配器。

    你将在 assess 中接入选定供应商的 SDK，并把真实响应转换为 Assessment。
    当前方法会抛出 NotImplementedError，供个人实验接手。
    """

    def assess(self, evidence: TaskEvidence) -> Assessment:
        # 这个方法故意留空，供你选择 SDK 后亲手实现真实请求。
        raise NotImplementedError("Implement the real model request in LAB-001.")
