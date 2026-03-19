Analyze the resume text below and produce career guidance in the required JSON schema.

Target role (optional). If provided, prioritize recommendations and gap analysis for it:
"{target_role}"

You are also given deterministic signals from a rule-based matching engine:
- extracted_skills: skills found via phrase matching
- role_matches: per-role match_percent, match_score, score_explanation, missing_skills, matched_skills

Deterministic signals:
extracted_skills:
{extracted_skills_json}

role_matches:
{role_matches_json}

You MUST:
- Use role_matches to drive gaps (copy missing_skills and matched_skills for each role)
- Use match_score/match_percent/score_explanation from role_matches in roles[]
- Add resume_impact_lines that the student can literally paste into a resume (2-4 bullets)
- Set profile.target_role to the provided target_role (or null if empty)

Resume text:
"""
{resume_text}
"""

Instructions:
- Infer likely domain(s) (e.g., data, web, security, cloud, product).
- Recommend 3-5 roles with fit reasons grounded in the resume.
- For each recommended role: list missing skills and suggested learning topics.
- Generate a 30/60/90 day roadmap with goals, projects, and tools.
- Add practical suggestions (portfolio, LinkedIn, interview prep, certifications only if truly relevant).

