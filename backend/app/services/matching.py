from __future__ import annotations

import re
from dataclasses import dataclass

from app.services.role_requirements import RoleSkillProfile


@dataclass(frozen=True)
class MatchResult:
    """Represents the calculated overlap between a resume and a role's requirements."""
    role: str
    required_skills: list[str]
    matched_skills: list[str]
    missing_skills: list[str]
    match_percent: float  # 0..1
    match_score: int  # 0..100
    score_explanation: str


def _normalize_skill(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def extract_skills_deterministic(*, resume_text: str, known_skills: list[str]) -> list[str]:
    """
    Deterministic skill extraction: match known skill phrases in resume text.
    - Case-insensitive
    - Word-boundary-ish matching for short tokens (e.g., SQL) to reduce false positives
    """
    text = resume_text.lower()
    found: set[str] = set()

    # Longer skills first to prefer phrases (e.g., "machine learning" before "learning")
    for skill in sorted(known_skills, key=len, reverse=True):
        norm = _normalize_skill(skill)
        if not norm:
            continue
        if len(norm) <= 4 and norm.isalnum():
            # e.g. sql, html, css
            pattern = rf"(?<![a-z0-9]){re.escape(norm)}(?![a-z0-9])"
        else:
            pattern = rf"(?<![a-z0-9]){re.escape(norm)}(?![a-z0-9])"
        if re.search(pattern, text):
            found.add(skill)

    return sorted(found)


def compute_role_match(*, resume_skills: list[str], role: str, role_requirements: dict[str, RoleSkillProfile]) -> MatchResult:
    """
    Computes a weighted match score (0-100) and returns detailed coverage metrics.
    Weights: 60% Core, 25% Secondary, 15% Nice-to-have.
    """
    profile = role_requirements.get(role)
    if not profile:
        return MatchResult(
            role=role,
            required_skills=[],
            matched_skills=[],
            missing_skills=[],
            match_percent=0.0,
            match_score=0,
            score_explanation="No structured requirements available for this role.",
        )

    core = profile.core_skills
    secondary = profile.secondary_skills
    nice = profile.nice_to_have

    req = sorted({*core, *secondary, *nice})

    resume_norm = {_normalize_skill(s): s for s in resume_skills}

    def _coverage(skills: list[str]) -> tuple[list[str], list[str], float]:
        if not skills:
            return [], skills, 0.0
        matched_: list[str] = []
        missing_: list[str] = []
        for r in skills:
            rn = _normalize_skill(r)
            if rn in resume_norm:
                matched_.append(resume_norm[rn])
            else:
                missing_.append(r)
        coverage = len(matched_) / max(1, len(skills))
        return matched_, missing_, coverage

    core_matched, core_missing, core_cov = _coverage(core)
    sec_matched, sec_missing, sec_cov = _coverage(secondary)
    nice_matched, nice_missing, nice_cov = _coverage(nice)

    weighted = core_cov * 0.6 + sec_cov * 0.25 + nice_cov * 0.15
    score = int(round(weighted * 100))
    score = max(0, min(100, score))

    matched_all = sorted({*core_matched, *sec_matched, *nice_matched})
    missing_all = sorted({*core_missing, *sec_missing, *nice_missing})

    # Overall match_percent as unweighted coverage across all required skills
    match_percent = len(matched_all) / max(1, len(req))

    explanation_parts = []
    if core:
        explanation_parts.append(f"core skills: matched {len(core_matched)}/{len(core)}")
    if secondary:
        explanation_parts.append(f"secondary skills: matched {len(sec_matched)}/{len(secondary)}")
    if nice:
        explanation_parts.append(f"nice-to-have: matched {len(nice_matched)}/{len(nice)}")
    if not explanation_parts:
        explanation_parts.append("no structured skill categories defined")
    score_explanation = (
        f"Weighted score {score}/100 using 60% core, 25% secondary, 15% nice-to-have; "
        + "; ".join(explanation_parts)
        + "."
    )

    return MatchResult(
        role=role,
        required_skills=req,
        matched_skills=matched_all,
        missing_skills=missing_all,
        match_percent=match_percent,
        match_score=score,
        score_explanation=score_explanation,
    )

