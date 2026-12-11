from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class IssueRequest(BaseModel):
    member_id: str = Field(..., min_length=1, max_length=40)
    barcode: str = Field(..., min_length=1, max_length=100)
    loan_days: int = Field(default=14, ge=1, le=90)

    model_config = ConfigDict(str_strip_whitespace=True)


class ReturnRequest(BaseModel):
    barcode: str = Field(..., min_length=1, max_length=100)

    model_config = ConfigDict(str_strip_whitespace=True)


class FinePaymentRequest(BaseModel):
    payment_method: Literal["cash", "upi", "card"]

    model_config = ConfigDict(str_strip_whitespace=True)
