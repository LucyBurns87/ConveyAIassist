"""Pydantic shape of the AI review response; rejects malformed model output early."""
from pydantic import BaseModel


class CitationIn(BaseModel):
    segment_id: int
    quote: str = ""


class FindingIn(BaseModel):
    category: str = "risk"        # risk | discrepancy (normalised when stored)
    severity: str = "medium"      # high | medium | low (normalised when stored)
    title: str = ""
    detail: str = ""
    recommendation: str = ""
    citations: list[CitationIn] = []


class EnquiryIn(BaseModel):
    finding_index: int | None = None  # index into findings, links enquiry to its finding
    text: str = ""


class ReviewResult(BaseModel):
    findings: list[FindingIn] = []
    enquiries: list[EnquiryIn] = []
