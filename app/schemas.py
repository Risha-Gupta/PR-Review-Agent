from typing import Literal, Optional
from pydantic import BaseModel, Field

Severity = Literal["info", "low", "medium", "high"]

class Finding(BaseModel):
    file: str = Field(description="Path exactly as shown in the diff header")
    line: int = Field(ge=1, description="New-file line number, copied from the L<number> prefix of an added line")
    severity: Severity
    message: str = Field(min_length=5, max_length=600)
    suggestion: Optional[str] = Field(default=None, max_length=1000)

class Draft(BaseModel):
    summary: str = Field(max_length=800)
    findings: list[Finding] = Field(default_factory=list)