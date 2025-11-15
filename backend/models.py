from typing import Literal

from pydantic import BaseModel, Field


class Assignment(BaseModel):
    shipment: str = Field(pattern=r"^SHP-[0-9]{4}$")
    investigation: str = Field(min_length=1, max_length=6000)


class Resolution(BaseModel):
    recommendation: str
    alternatives: list[str]
    uncertainties: list[str]
    compensation: str
    citations: list[str] = Field(description="Exact chunk IDs returned by search_knowledge")
    action: Literal["advice", "reroute", "claim"]
    target: str = Field(description="Route ID for reroute, agreement citation for claim, empty for advice")


class Findings(BaseModel):
    answer: str
    citations: list[str] = Field(description="Exact IDs from this turn's shipment records or specialist evidence")


class Handoff(BaseModel):
    report: Resolution
    evidence: dict[str, str]
    trace: list[str]

