"""Provider-neutral LAB-001 environment configuration."""

from collections.abc import Mapping
from dataclasses import dataclass, field
import math
import os


class ConfigError(ValueError):
    """配置校验失败时抛出的异常。

    CLI 捕获它并输出可读的配置错误。可类比 Java 的 IllegalArgumentException。
    """


@dataclass(frozen=True)
class Settings:
    """保存模型供应商、模型名、密钥和超时的配置对象。

    load_settings 从环境变量构建它。Mock 模式允许缺省模型凭据，
    真实模型实验可调用 require_real_model 检查配置是否齐全。
    """

    provider: str | None
    model_name: str | None
    # 类似在 Java 的 toString() 里省略敏感字段，这里禁止 repr 展示密钥值。
    api_key: str | None = field(repr=False)
    timeout_seconds: float

    def require_real_model(self) -> None:
        if not all((self.provider, self.model_name, self.api_key)):
            raise ConfigError(
                "Set WMS_MODEL_PROVIDER, WMS_MODEL_NAME and WMS_MODEL_API_KEY."
            )


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    # 默认读取真实环境，类似 System.getenv()。测试可传入自己的字典，互不影响。
    env = os.environ if environ is None else environ
    message = "WMS_MODEL_TIMEOUT_SECONDS must be a finite number greater than zero."
    try:
        timeout = float(env.get("WMS_MODEL_TIMEOUT_SECONDS", "15"))
    except ValueError:
        raise ConfigError(message) from None
    # float 能解析 nan 和 inf，因此转换成功之后还要检查范围。
    if not math.isfinite(timeout) or timeout <= 0:
        raise ConfigError(message)
    return Settings(
        env.get("WMS_MODEL_PROVIDER", "").strip() or None,
        env.get("WMS_MODEL_NAME", "").strip() or None,
        env.get("WMS_MODEL_API_KEY", "").strip() or None,
        timeout,
    )
