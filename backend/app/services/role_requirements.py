from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


ROLE_REQUIREMENTS: dict[str, list[str]] = {
    "AI Engineer": ["Python", "Machine Learning", "Deep Learning", "NLP", "TensorFlow", "PyTorch", "Docker"],
    "Data Scientist": ["Python", "Statistics", "SQL", "Machine Learning", "Data Visualization"],
    "Frontend Developer": ["HTML", "CSS", "JavaScript", "React", "TypeScript"],
    "Backend Engineer": ["Python", "FastAPI", "SQL", "API Design", "Docker", "Testing"],
    "ML Engineer": ["Python", "Machine Learning", "MLOps", "Model Deployment", "Docker", "CI/CD"],
    "Data Analyst": ["SQL", "Excel", "Python", "Data Visualization", "Dashboards"],
}


@dataclass(frozen=True)
class JobDescription:
    id: str
    role: str
    company: str
    requirements: list[str]
    nice_to_have: list[str]


@dataclass(frozen=True)
class RoleSkillProfile:
    core_skills: list[str]
    secondary_skills: list[str]
    nice_to_have: list[str]


def load_job_dataset(dataset_path: str | None = None) -> list[JobDescription]:
    if dataset_path is None:
        # Prefer the scaled dataset; fall back to the smaller sample if needed.
        root = Path(__file__).resolve().parents[1] / "data"
        scaled = root / "job_descriptions.json"
        sample = root / "job_descriptions.sample.json"
        dataset_path = str(scaled if scaled.exists() else sample)
    data = json.loads(Path(dataset_path).read_text(encoding="utf-8"))
    jobs: list[JobDescription] = []
    for jd in data.get("jobs", []):
        jobs.append(
            JobDescription(
                id=str(jd.get("id", "")),
                role=str(jd.get("role", "")),
                company=str(jd.get("company", "")),
                requirements=list(jd.get("requirements", [])),
                nice_to_have=list(jd.get("nice_to_have", [])),
            )
        )
    return jobs


def build_role_requirements_from_dataset(jobs: list[JobDescription]) -> dict[str, RoleSkillProfile]:
    """
    Build a per-role skill profile with core / secondary / nice-to-have skills.

    Heuristic:
    - Baseline ROLE_REQUIREMENTS are treated as core skills.
    - Dataset requirements are also core skills.
    - Dataset nice_to_have are nice-to-have skills.
    - Secondary skills are the remaining core-like skills once you remove an inner "core" subset.
      (For simplicity we currently treat all core as 'core', and leave secondary empty.
       This keeps the model understandable and can be refined later per-role.)
    """
    merged_core: dict[str, set[str]] = {k: set(v) for k, v in ROLE_REQUIREMENTS.items()}
    merged_nice: dict[str, set[str]] = {}

    for jd in jobs:
        merged_core.setdefault(jd.role, set()).update(jd.requirements)
        if jd.nice_to_have:
            merged_nice.setdefault(jd.role, set()).update(jd.nice_to_have)

    profiles: dict[str, RoleSkillProfile] = {}
    for role, core in merged_core.items():
        nice = merged_nice.get(role, set())
        # For now, secondary_skills is empty; all coverage importance is driven via weights.
        profiles[role] = RoleSkillProfile(
            core_skills=sorted(core),
            secondary_skills=[],
            nice_to_have=sorted(nice),
        )
    return profiles

