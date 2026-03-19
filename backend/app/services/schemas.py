from __future__ import annotations

from pydantic import BaseModel, Field


class ResumeProfile(BaseModel):
    skills: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list, description="Extracted education highlights")
    experience_level: str = Field(..., description="Intern|Junior|Mid|Senior|Unknown")
    target_role: str | None = Field(default=None, description="User-selected career goal (optional)")


class RecommendedRole(BaseModel):
    title: str = Field(..., min_length=2)
    seniority: str = Field(..., description="e.g., Intern / Junior / Mid / Senior")
    fit_reason: str = Field(..., min_length=20)
    confidence: float = Field(..., ge=0.0, le=1.0)
    match_score: int = Field(..., ge=0, le=100, description="Deterministic match score 0-100")
    match_percent: float = Field(..., ge=0.0, le=1.0, description="Deterministic match percent 0-1")
    score_explanation: str = Field(..., description="Human-readable explanation of the score")


class SkillGap(BaseModel):
    role: str = Field(..., min_length=2)
    missing_skills: list[str] = Field(default_factory=list)
    suggested_learning: list[str] = Field(default_factory=list, description="High-level resources/topics")
    matched_skills: list[str] = Field(default_factory=list)


class RoadmapPhase(BaseModel):
    days: str = Field(..., description="e.g., 0-30, 31-60, 61-90")
    goals: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)


class CareerCopilotResponse(BaseModel):
    profile: ResumeProfile
    roles: list[RecommendedRole]
    gaps: list[SkillGap]
    roadmap: list[RoadmapPhase]
    suggestions: list[str] = Field(default_factory=list)
    resume_impact_lines: list[str] = Field(default_factory=list)
    evaluation: dict = Field(default_factory=dict, description="Metadata about scoring and consistency checks")

