from typing import Literal

from pydantic import BaseModel


class ExportRequest(BaseModel):
    kind: Literal["invoices", "payments", "exceptions"]
    format: Literal["csv", "pdf", "both"] = "both"


class ExportOut(BaseModel):
    sent_to: str
