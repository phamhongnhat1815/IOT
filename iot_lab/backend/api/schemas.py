"""Validated request bodies for the shared mobile and web API."""

from pydantic import BaseModel, Field


class ScheduleInput(BaseModel):
    hour: str = Field(pattern=r"^\d{2}:\d{2}$")
    weekdays: list[int] = Field(min_length=1, max_length=7)
    grace_minutes: int = Field(ge=1, le=1440)
    enabled: bool = True


class CloseInput(BaseModel):
    outcome: str = Field(pattern=r"^(contacted|assisted|false_alarm)$")


class PushInput(BaseModel):
    token: str = Field(
        pattern=r"^(ExponentPushToken|ExpoPushToken)\[[A-Za-z0-9_-]+\]$", max_length=200
    )
