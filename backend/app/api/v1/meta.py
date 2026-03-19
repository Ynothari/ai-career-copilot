from __future__ import annotations

from fastapi import APIRouter

from app.services.role_requirements import build_role_requirements_from_dataset, load_job_dataset

router = APIRouter()


@router.get("/roles")
def list_roles():
    jobs = load_job_dataset()
    profiles = build_role_requirements_from_dataset(jobs)
    roles = []
    for role, profile in sorted(profiles.items(), key=lambda x: x[0]):
        roles.append(
            {
                "role": role,
                "core_skills": profile.core_skills,
                "secondary_skills": profile.secondary_skills,
                "nice_to_have": profile.nice_to_have,
            }
        )
    return {"roles": roles}


@router.get("/skills")
def list_skills():
    jobs = load_job_dataset()
    profiles = build_role_requirements_from_dataset(jobs)
    skill_set: set[str] = set()
    for profile in profiles.values():
        skill_set.update(profile.core_skills)
        skill_set.update(profile.secondary_skills)
        skill_set.update(profile.nice_to_have)
    return {"skills": sorted(skill_set)}

