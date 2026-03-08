from __future__ import annotations

import pathlib
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = pathlib.Path(__file__).parent.parent.parent.parent
_CONFIG_YAML = _PROJECT_ROOT / "config" / "settings.yaml"

load_dotenv(_PROJECT_ROOT / ".env")


class ArkSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ARK_", extra="ignore")

    api_key: str = ""
    base_url: str = "https://ark.cn-beijing.volces.com/api/v3"
    model: str = "ep-20250208161837-db5qq"


class FeishuSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FEISHU_", extra="ignore")

    bot_webhook_url: str = ""
    bot_webhook_secret: str = ""
    app_id: str = ""
    app_secret: str = ""
    bitable_app_token: str = ""
    bitable_table_id: str = ""


class ScheduleSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    cron: str = "0 8 * * *"
    timezone: str = "Asia/Shanghai"


class PipelineSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    min_sources: int = 1
    max_data_age_hours: int = 72
    min_opportunity_score: float = 0.6


class CollectorSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    enabled: list[str] = []
    default_timeout: int = 60
    max_concurrent: int = 10

    @field_validator("enabled", mode="before")
    @classmethod
    def coerce_none_to_empty(cls, v: Any) -> list[str]:
        if v is None:
            return []
        return v  # type: ignore[return-value]


class AnalysisSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    max_trends_per_run: int = 50
    temperature: float = 0.7
    max_tokens: int = 4096


class NotificationSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    max_retries: int = 3
    min_notify_score: float = 0.65


class RateLimitSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    default_rpm: int = 30
    overrides: dict[str, int] = {}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ark: ArkSettings = ArkSettings()
    feishu: FeishuSettings = FeishuSettings()
    schedule: ScheduleSettings = ScheduleSettings()
    pipeline: PipelineSettings = PipelineSettings()
    collectors: CollectorSettings = CollectorSettings()
    analysis: AnalysisSettings = AnalysisSettings()
    notification: NotificationSettings = NotificationSettings()
    rate_limits: RateLimitSettings = RateLimitSettings()

    @classmethod
    def load(cls) -> "Settings":
        raw: dict[str, Any] = {}
        if _CONFIG_YAML.exists():
            with _CONFIG_YAML.open() as f:
                raw = yaml.safe_load(f) or {}

        schedule_data = raw.get("schedule", {})
        pipeline_data = raw.get("pipeline", {})
        collectors_data = raw.get("collectors", {})
        analysis_data = raw.get("analysis", {})
        notification_data = raw.get("notification", {})
        rate_limits_data = raw.get("rate_limits", {})

        return cls(
            ark=ArkSettings(),
            feishu=FeishuSettings(),
            schedule=ScheduleSettings(**schedule_data),
            pipeline=PipelineSettings(**pipeline_data),
            collectors=CollectorSettings(**collectors_data),
            analysis=AnalysisSettings(**analysis_data),
            notification=NotificationSettings(**notification_data),
            rate_limits=RateLimitSettings(**rate_limits_data),
        )
