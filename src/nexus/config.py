"""Central configuration: one ``nexus.yml`` plus environment-variable overrides.

Resolution order (highest precedence last):
  1. built-in defaults below
  2. ``nexus.yml`` in the current working directory (or ``NEXUS_CONFIG`` path)
  3. environment variables / ``.env`` (prefix ``NEXUS_``, nested via ``__``)

Credentials are NEVER read from ``nexus.yml`` directly in a committed file —
``nexus.yml`` holds endpoints/backend choices; secrets come from the
environment or an untracked ``.env``.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES_DIR = REPO_ROOT / "fixtures"


class CalderaSettings(BaseModel):
    url: str = "http://localhost:8888"
    api_key_red: str = Field(default="ADMIN123", description="read from NEXUS_ENGINE__CALDERA__API_KEY_RED")


class SliverSettings(BaseModel):
    config_path: str = "~/.sliver-client/configs/default.cfg"


class Neo4jSettings(BaseModel):
    uri: str = "bolt://localhost:7687"
    user: str = "neo4j"
    password: str = "nexus-dev-password"
    database: str = "neo4j"


class WazuhSettings(BaseModel):
    api_url: str = "https://localhost:55000"
    username: str = "wazuh"
    password: str = "wazuh"
    verify_tls: bool = False


class ElasticSettings(BaseModel):
    url: str = "https://localhost:9200"
    api_key: str = ""
    verify_tls: bool = False


class EngineSettings(BaseModel):
    default_executor: Literal["caldera", "sliver", "atomic", "impacket", "netexec"] = "caldera"
    caldera: CalderaSettings = Field(default_factory=CalderaSettings)
    sliver: SliverSettings = Field(default_factory=SliverSettings)


class DetectSettings(BaseModel):
    default_siem: Literal["wazuh", "elastic", "fixture"] = "fixture"
    wazuh: WazuhSettings = Field(default_factory=WazuhSettings)
    elastic: ElasticSettings = Field(default_factory=ElasticSettings)
    sigma_rules_dir: str = "fixtures/sigma_rules"


class LabSettings(BaseModel):
    default_provider: Literal["vagrant", "terraform", "none"] = "none"
    default_profile: Literal["light", "full"] = "light"


class GraphSettings(BaseModel):
    neo4j: Neo4jSettings = Field(default_factory=Neo4jSettings)
    use_fixture: bool = True


class NexusSettings(BaseSettings):
    """Root settings object. Instantiate via :func:`get_settings`."""

    model_config = SettingsConfigDict(
        env_prefix="NEXUS_",
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    engine: EngineSettings = Field(default_factory=EngineSettings)
    detect: DetectSettings = Field(default_factory=DetectSettings)
    lab: LabSettings = Field(default_factory=LabSettings)
    graph: GraphSettings = Field(default_factory=GraphSettings)
    api_bind: str = "0.0.0.0:8000"
    api_auth_token: str = Field(default="", description="If set, FastAPI requires this bearer token")

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # Priority, highest first: explicit init kwargs > env vars > .env > nexus.yml > defaults.
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            _YamlConfigSource(settings_cls),
            file_secret_settings,
        )


class _YamlConfigSource(PydanticBaseSettingsSource):
    """Reads ``nexus.yml`` (or ``$NEXUS_CONFIG``) as a settings source with the
    *lowest* priority, so real environment variables/.env always win over it.
    """

    def get_field_value(self, field, field_name):  # pragma: no cover - required by ABC
        return None, field_name, False

    def __call__(self) -> dict:
        path = Path(os.environ.get("NEXUS_CONFIG", "nexus.yml"))
        if not path.exists():
            return {}
        with path.open() as fh:
            return yaml.safe_load(fh) or {}


@lru_cache
def get_settings() -> NexusSettings:
    """Load settings: nexus.yml (non-secret config) merged under env overrides (secrets)."""
    return NexusSettings()


def reset_settings_cache() -> None:
    """Used by tests that mutate the environment between cases."""
    get_settings.cache_clear()
