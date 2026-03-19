from __future__ import annotations

import json

from pydantic import ValidationError

from app.core.logging import get_logger
from app.services.llm_client import LLMError, build_llm_client
from app.services.schemas import CareerCopilotResponse
from app.services.matching import compute_role_match, extract_skills_deterministic
from app.services.role_requirements import build_role_requirements_from_dataset, load_job_dataset
from utils.prompt_loader import load_prompt

log = get_logger(__name__)


class CareerCopilotService:
    """
    Orchestrates the entire career analysis pipeline.
    Combines deterministic skill extraction with LLM-powered role scoring.
    """

    def __init__(self) -> None:
        self._llm = build_llm_client()
        self._system_prompt = load_prompt("prompts/career_copilot_system.md")
        self._user_template = load_prompt("prompts/career_copilot_user.md")

        jobs = load_job_dataset()
        self._role_requirements = build_role_requirements_from_dataset(jobs)

        self._scoring_version = "weighted_v1"

    async def analyze(self, *, resume_text: str, target_role: str | None) -> CareerCopilotResponse:

        # -------------------------------
        # STEP 1: Deterministic Skill Extraction
        # -------------------------------
        known_skills = sorted(
            {
                skill
                for profile in self._role_requirements.values()
                for skill in (
                    profile.core_skills
                    + profile.secondary_skills
                    + profile.nice_to_have
                )
            }
        )

        extracted_skills = extract_skills_deterministic(
            resume_text=resume_text,
            known_skills=known_skills
        )

        # -------------------------------
        # STEP 2: Role Matching (Deterministic)
        # -------------------------------
        role_matches = []

        for role in sorted(self._role_requirements.keys()):
            mr = compute_role_match(
                resume_skills=extracted_skills,
                role=role,
                role_requirements=self._role_requirements
            )

            role_matches.append(
                {
                    "role": role,
                    "match_percent": mr.match_percent,
                    "match_score": mr.match_score,
                    "matched_skills": mr.matched_skills,
                    "missing_skills": mr.missing_skills,
                    "score_explanation": mr.score_explanation,
                }
            )

        # -------------------------------
        # STEP 3: Build Prompt
        # -------------------------------
        user_prompt = self._user_template.format(
            resume_text=resume_text,
            target_role=(target_role or "").strip(),
            extracted_skills_json=json.dumps(extracted_skills, ensure_ascii=False, indent=2),
            role_matches_json=json.dumps(role_matches, ensure_ascii=False, indent=2),
        )

        # -------------------------------
        # STEP 4: LLM CALL
        # -------------------------------
        try:
            raw = await self._llm.generate_json(
                system=self._system_prompt,
                user=user_prompt
            )

        except Exception as e:
            log.error("llm_call_failed", error=str(e))
            raise LLMError(f"LLM call failed: {str(e)}")

        # -------------------------------
        # STEP 5: 🔥 FIX LLM OUTPUT
        # -------------------------------
        if "roles" in raw and isinstance(raw["roles"], list):

            for role in raw["roles"]:

                # ✅ Fix match_percent (convert 0–100 → 0–1)
                if "match_percent" in role:
                    try:
                        if float(role["match_percent"]) > 1:
                            role["match_percent"] = round(float(role["match_percent"]) / 100, 4)
                    except Exception:
                        role["match_percent"] = 0.0

                # ✅ Ensure score_explanation exists
                if "score_explanation" not in role:
                    role["score_explanation"] = "Auto-generated explanation based on skill matching"

                # ✅ Ensure match_score exists
                if "match_score" not in role:
                    role["match_score"] = 0

                # ✅ Ensure matched_skills exists
                if "matched_skills" not in role:
                    role["matched_skills"] = []

                # ✅ Ensure missing_skills exists
                if "missing_skills" not in role:
                    role["missing_skills"] = []

        # -------------------------------
        # STEP 6: Attach Metadata
        # -------------------------------
        raw.setdefault("evaluation", {})
        raw["evaluation"].setdefault("scoring_version", self._scoring_version)
        raw["evaluation"].setdefault("deterministic", True)

        # -------------------------------
        # STEP 7: Validate Output Schema
        # -------------------------------
        try:
            return CareerCopilotResponse.model_validate(raw)

        except ValidationError as e:
            log.warning(
                "ai_response_schema_invalid",
                errors=json.loads(e.json()),
            )
            raise LLMError("AI response did not match required schema.") from e