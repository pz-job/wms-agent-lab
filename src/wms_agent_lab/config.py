"""Provider-neutral LAB-001 environment configuration."""

from collections.abc import Mapping
from dataclasses import dataclass, field
import math
import os


class ConfigError(ValueError):
    """An invalid or incomplete environment configuration."""


@dataclass(frozen=True)
class Settings:
    provider: str | None
    model_name: str | None
    api_key: str | None = field(repr=False)
    timeout_seconds: float

    def require_real_model(self) -> None:
        if not all((self.provider, self.model_name, self.api_key)):
            raise ConfigError(
                "Set WMS_MODEL_PROVIDER, WMS_MODEL_NAME and WMS_MODEL_API_KEY."
            )


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if environ is None else environ
    message = "WMS_MODEL_TIMEOUT_SECONDS must be a finite number greater than zero."
    try:
        timeout = float(env.get("WMS_MODEL_TIMEOUT_SECONDS", "15"))
    except ValueError:
        raise ConfigError(message) from None
    if not math.isfinite(timeout) or timeout <= 0:
        raise ConfigError(message)
    return Settings(
        env.get("WMS_MODEL_PROVIDER", "").strip() or None,
        env.get("WMS_MODEL_NAME", "").strip() or None,
        env.get("WMS_MODEL_API_KEY", "").strip() or None,
        timeout,
    )
