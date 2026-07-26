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


class LcdPrintRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    speed: int = Field(default=0, ge=0, le=2000)
    clear: bool = False


class Esp32Payload(BaseModel):
    line1: str
    line2: str


class HealthResponse(BaseModel):
    status: str
    service: str


class ErrorResponse(BaseModel):
    detail: str
