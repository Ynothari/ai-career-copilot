from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any

import requests
import streamlit as st
from dotenv import load_dotenv
from fpdf import FPDF


repo_root = Path(__file__).resolve().parents[1]
load_dotenv(repo_root / ".env", override=False)


def get_backend_url() -> str:
    return os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")


def call_analyze_resume(*, backend_url: str, file_name: str, file_bytes: bytes, target_role: str) -> dict[str, Any]:
    files = {"file": (file_name, file_bytes)}
    data = {"target_role": target_role} if target_role.strip() else {}
    headers = {"X-User-Id": st.session_state.get("user_id", "anonymous")}
    resp = requests.post(f"{backend_url}/v1/resume/analyze", files=files, data=data, headers=headers, timeout=120)
    if resp.status_code >= 400:
        try:
            detail = resp.json()
        except Exception:
            detail = resp.text
        raise RuntimeError(f"Backend error ({resp.status_code}): {detail}")
    return resp.json()

def call_history(*, backend_url: str) -> dict[str, Any]:
    headers = {"X-User-Id": st.session_state.get("user_id", "anonymous")}
    resp = requests.get(f"{backend_url}/v1/resume/history", headers=headers, timeout=30)
    if resp.status_code >= 400:
        return {"items": []}
    return resp.json()


def build_pdf_report(result: dict[str, Any]) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "AI Career Copilot Report", ln=True)

    pdf.set_font("Arial", size=11)
    profile = result.get("profile", {})
    pdf.ln(4)
    pdf.cell(0, 8, f"Experience level: {profile.get('experience_level', 'Unknown')}", ln=True)
    pdf.cell(0, 8, f"Target role: {profile.get('target_role') or '-'}", ln=True)

    roles = result.get("roles", [])
    if roles:
        pdf.ln(4)
        pdf.set_font("Arial", "B", 13)
        pdf.cell(0, 8, "Role Scores", ln=True)
        pdf.set_font("Arial", size=11)
        for r in sorted(roles, key=lambda x: int(x.get("match_score", 0)), reverse=True):
            title = r.get("title", "Role")
            score = int(r.get("match_score", 0))
            pdf.cell(0, 6, f"{title}: {score}/100", ln=True)

    roadmap = result.get("roadmap", [])
    if roadmap:
        pdf.ln(4)
        pdf.set_font("Arial", "B", 13)
        pdf.cell(0, 8, "Roadmap (30/60/90)", ln=True)
        pdf.set_font("Arial", size=11)
        for phase in roadmap:
            pdf.cell(0, 6, f"Days {phase.get('days','')}", ln=True)
            for g in phase.get("goals", []):
                pdf.multi_cell(0, 5, f"- Goal: {g}")

    impact = result.get("resume_impact_lines", [])
    if impact:
        pdf.ln(4)
        pdf.set_font("Arial", "B", 13)
        pdf.cell(0, 8, "Resume Impact Lines", ln=True)
        pdf.set_font("Arial", size=11)
        for line in impact:
            pdf.multi_cell(0, 5, f"- {line}")

    return pdf.output(dest="S").encode("latin-1")


st.set_page_config(page_title="AI Career Copilot", layout="wide")

st.title("AI Career Copilot")
st.caption("Upload your resume to get career roles, skill gaps, and a 30/60/90-day roadmap.")

backend_url = get_backend_url()

if "user_id" not in st.session_state:
    st.session_state["user_id"] = str(uuid.uuid4())

with st.sidebar:
    st.subheader("Settings")
    st.write(f"Backend: `{backend_url}`")
    target_role = st.text_input("Target role (optional)", placeholder="e.g., Data Analyst, Backend Engineer")
    st.caption(f"Session: `{st.session_state['user_id'][:8]}`")

tab_analyze, tab_history = st.tabs(["Analyze", "History"])

with tab_analyze:
    st.subheader("Upload Resume")
    uploaded = st.file_uploader("PDF or DOCX", type=["pdf", "docx"])
    analyze = st.button("Analyze", type="primary", use_container_width=True, disabled=uploaded is None)

    result: dict[str, Any] | None = None
    if analyze and uploaded is not None:
        try:
            progress = st.progress(0, text="Uploading resume…")
            progress.progress(25, text="Extracting text…")
            progress.progress(50, text="Running hybrid analysis (rules + LLM)…")
            with st.spinner("Generating results..."):
                result = call_analyze_resume(
                    backend_url=backend_url,
                    file_name=uploaded.name,
                    file_bytes=uploaded.getvalue(),
                    target_role=target_role,
                )
            progress.progress(100, text="Done")
        except Exception as e:
            st.error(str(e))

    if result:
        profile = result.get("profile", {})
        roles = result.get("roles", [])
        gaps = result.get("gaps", [])
        roadmap = result.get("roadmap", [])
        suggestions = result.get("suggestions", [])
        impact_lines = result.get("resume_impact_lines", [])
        evaluation = result.get("evaluation", {})

        st.divider()

        st.subheader("Resume Profile")
        c1, c2, c3 = st.columns(3)
        c1.metric("Experience level", profile.get("experience_level", "Unknown"))
        c2.metric("Extracted skills", str(len(profile.get("skills", []))))
        c3.metric("Target role", profile.get("target_role") or "—")
        with st.expander("Extracted skills"):
            st.write(profile.get("skills", []))

        # Best-fit role badge + comparison view
        if roles:
            roles_sorted = sorted(roles, key=lambda r: int(r.get("match_score", 0)), reverse=True)
            best = roles_sorted[0]
            st.markdown(
                f"**Best Fit Role:** `{best.get('title','Role')}` — {int(best.get('match_score',0))}/100"
            )
            st.bar_chart(
                {
                    "score": {
                        r.get("title", "Role"): int(r.get("match_score", 0))
                        for r in roles_sorted
                    }
                }
            )

        st.subheader("Career Suggestions (with deterministic scores)")
        if not roles:
            st.warning("No roles returned.")
        else:
            roles_sorted = sorted(roles, key=lambda r: int(r.get("match_score", 0)), reverse=True)
            for r in roles_sorted:
                title = r.get("title", "Role")
                score = int(r.get("match_score", 0))
                pct = float(r.get("match_percent", 0.0))
                with st.expander(f"{title} — score {score}/100 (match {pct:.0%})", expanded=True):
                    st.progress(min(max(score, 0), 100) / 100.0)
                    st.write(r.get("fit_reason", ""))
                    st.caption(f"Score explanation: {r.get('score_explanation','')}")
                    st.caption(f"LLM confidence: {float(r.get('confidence', 0.0)):.2f}")

        st.subheader("Skill Gaps (deterministic)")
        if not gaps:
            st.warning("No gaps returned.")
        else:
            for g in gaps:
                st.markdown(f"**Role:** {g.get('role','')}")
                cols = st.columns(3)
                with cols[0]:
                    st.markdown("**Matched skills**")
                    st.write(g.get("matched_skills", []))
                with cols[1]:
                    st.markdown("**Missing skills**")
                    st.write(g.get("missing_skills", []))
                with cols[2]:
                    st.markdown("**Suggested learning**")
                    st.write(g.get("suggested_learning", []))
                st.divider()

        st.subheader("Learning Roadmap (30/60/90)")
        if not roadmap:
            st.warning("No roadmap returned.")
        else:
            for phase in roadmap:
                st.markdown(f"### Days {phase.get('days','')}")
                cols = st.columns(3)
                with cols[0]:
                    st.markdown("**Goals**")
                    st.write(phase.get("goals", []))
                with cols[1]:
                    st.markdown("**Projects**")
                    st.write(phase.get("projects", []))
                with cols[2]:
                    st.markdown("**Tools**")
                    st.write(phase.get("tools", []))

        st.subheader("Resume Impact Lines")
        st.write(impact_lines)

        st.subheader("Evaluation Metadata")
        st.json(evaluation)

        st.subheader("Suggestions")
        st.write(suggestions)

        with st.expander("Raw JSON"):
            st.code(json.dumps(result, indent=2), language="json")

        pdf_bytes = build_pdf_report(result)
        st.download_button(
            "Download PDF Report",
            data=pdf_bytes,
            file_name="career_copilot_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

with tab_history:
    st.subheader("Previous Analyses")
    history = call_history(backend_url=backend_url)
    items = history.get("items", [])
    if not items:
        st.info("No history yet. Run an analysis first.")
    else:
        for it in reversed(items):
            created = it.get("created_at_iso", "")
            t_role = it.get("target_role") or "—"
            with st.expander(f"{created} — target: {t_role}", expanded=False):
                st.write(it.get("roles", []))

