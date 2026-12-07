"""Pydantic schemas for Stage 1 intent analysis, Stage 2 prompt building, and API payloads."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

TaskType = Literal[
    "coding",
    "writing",
    "research",
    "analysis",
    "learning",
    "brainstorming",
    "planning",
    "data",
    "other",
]
AudienceLevel = Literal["beginner", "intermediate", "expert", "unknown"]
Complexity = Literal["simple", "complex"]
Ambiguity = Literal["low", "medium", "high"]
ImproveMode = Literal["default", "concise", "detailed", "coding", "research"]


def _clean_str_list(values: list[str]) -> list[str]:
    return [item.strip() for item in values if isinstance(item, str) and item.strip()]


class AnalysisResult(BaseModel):
    """Structured output returned by Stage 1 intent analysis."""

    task_type: TaskType
    core_goal: str = Field(min_length=1)
    domain: str = Field(min_length=1)
    audience_level: AudienceLevel
    implicit_needs: list[str] = Field(default_factory=list, max_length=4)
    constraints: list[str] = Field(default_factory=list)
    missing_info: list[str] = Field(default_factory=list, max_length=5)
    complexity: Complexity
    ambiguity: Ambiguity
    clarifying_questions: list[str] = Field(default_factory=list, max_length=3)
    desired_output: str = Field(min_length=1)

    @field_validator("core_goal", "domain", "desired_output")
    @classmethod
    def _strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank")
        return cleaned

    @field_validator(
        "implicit_needs",
        "constraints",
        "missing_info",
        "clarifying_questions",
        mode="before",
    )
    @classmethod
    def _normalize_list_items(cls, value: object) -> object:
        if isinstance(value, list):
            return _clean_str_list(value)
        return value

    @model_validator(mode="after")
    def _enforce_clarification_consistency(self) -> AnalysisResult:
        if self.ambiguity != "high":
            self.clarifying_questions = []
        elif self.complexity == "complex" and not self.clarifying_questions:
            raise ValueError("High-ambiguity complex queries must include 1 to 3 clarifying questions")
        return self


class BuildResult(BaseModel):
    """Structured output returned by Stage 2 prompt builder."""

    improved_prompt: str = Field(min_length=1)
    assumptions: list[str] = Field(default_factory=list)

    @field_validator("improved_prompt")
    @classmethod
    def _strip_prompt(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("improved_prompt must not be blank")
        return cleaned

    @field_validator("assumptions", mode="before")
    @classmethod
    def _normalize_assumptions(cls, value: object) -> object:
        if isinstance(value, list):
            return _clean_str_list(value)
        return value


class MergedResult(BaseModel):
    """Structured output when MERGE_STAGES=true combines Stage 1 and Stage 2."""

    analysis: AnalysisResult
    improved_prompt: str = ""
    assumptions: list[str] = Field(default_factory=list)

    @field_validator("assumptions", mode="before")
    @classmethod
    def _normalize_assumptions(cls, value: object) -> object:
        if isinstance(value, list):
            return _clean_str_list(value)
        return value

    @model_validator(mode="after")
    def _validate_prompt_when_needed(self) -> MergedResult:
        self.improved_prompt = self.improved_prompt.strip()
        if (
            self.analysis.complexity == "complex"
            and self.analysis.ambiguity != "high"
            and not self.improved_prompt
        ):
            raise ValueError("improved_prompt is required for complex non-high-ambiguity queries")
        return self


class ImproveRequest(BaseModel):
    """Incoming payload for POST /improve."""

    query: str
    answers: str | None = None
    mode: ImproveMode = "default"


class ResponseMeta(BaseModel):
    """Metadata returned with an improved prompt."""

    provider: str
    model: str
    cached: bool
    prompt_version: str


class ImproveOkResponse(BaseModel):
    """Response when Stage 2 builds an improved prompt."""

    status: Literal["ok"] = "ok"
    improved_prompt: str
    assumptions: list[str]
    analysis: AnalysisResult
    meta: ResponseMeta


class ImproveClarificationResponse(BaseModel):
    """Response when Stage 1 detects high ambiguity and needs clarification."""

    status: Literal["needs_clarification"] = "needs_clarification"
    questions: list[str] = Field(min_length=1, max_length=3)


class ImprovePassthroughResponse(BaseModel):
    """Response when Stage 1 classifies the query as simple."""

    status: Literal["passthrough"] = "passthrough"
    improved_prompt: str
    reason: str = "simple query"


class ProviderQuota(BaseModel):
    """Daily call budget usage for one provider."""

    provider: str
    model: str
    configured: bool
    calls_used: int
    daily_budget: int
    remaining: int
    reset_tz: str
    day_key: str


class QuotaResponse(BaseModel):
    """Response payload for GET /quota."""

    providers: list[ProviderQuota]


class HealthResponse(BaseModel):
    """Response payload for GET /health."""

    status: Literal["ok"] = "ok"
    prompt_version: str
    configured_providers: list[str]
