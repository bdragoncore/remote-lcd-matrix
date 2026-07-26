from datetime import datetime

from pydantic import BaseModel, Field, field_validator

LCD_COLS = 20


class LcdLineRequest(BaseModel):
    line1: str = Field(default="", max_length=LCD_COLS)
    line2: str = Field(default="", max_length=LCD_COLS)

    @field_validator("line1", "line2")
    @classmethod
    def normalize_line(cls, v: str) -> str:
        v = v.replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
        v = v[:LCD_COLS]
        return v


class LcdLineResponse(BaseModel):
    line1: str
    line2: str
    updated_at: datetime
    esp32_configured: bool


class Esp32Payload(BaseModel):
    line1: str
    line2: str


class HealthResponse(BaseModel):
    status: str
    service: str


class ErrorResponse(BaseModel):
    detail: str
