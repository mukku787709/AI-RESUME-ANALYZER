"""Unit tests for the deterministic resume analysis & scoring engine."""

import pytest

from analyzer.engine import analyze_resume, rewrite_bullet_locally
from analyzer.samples import SAMPLES


def test_strong_resume_beats_weak_resume():
    strong = SAMPLES[0]  # Senior Full-Stack Engineer
    weak = SAMPLES[2]    # Product Manager (Needs Polish)

    strong_res = analyze_resume(strong["resume_text"], strong["job_description"], strong["target_role"])
    weak_res = analyze_resume(weak["resume_text"], weak["job_description"], weak["target_role"])

    assert strong_res["overall_score"] > weak_res["overall_score"]
    assert strong_res["overall_score"] >= 75
    assert weak_res["subscores"]["impact_metrics"]["score"] < strong_res["subscores"]["impact_metrics"]["score"]
    assert len(weak_res["tone_audit"]["cliches_found"]) >= 2
    assert len(weak_res["tone_audit"]["weak_phrases_found"]) >= 3


def test_keyword_gap_detection():
    sample = SAMPLES[0]
    res = analyze_resume(sample["resume_text"], sample["job_description"])
    kw = res["keywords"]
    assert kw["has_job_description"] is True
    assert kw["match_percentage"] is not None
    matched_names = {m["skill"] for m in kw["matched_skills"]}
    missing_names = {m["skill"] for m in kw["missing_skills"]}
    assert "typescript" in matched_names
    assert "react" in matched_names
    assert "kubernetes" in missing_names or "datadog" in missing_names


def test_analysis_without_job_description():
    sample = SAMPLES[1]
    res = analyze_resume(sample["resume_text"])
    assert res["keywords"]["has_job_description"] is False
    assert res["keywords"]["match_percentage"] is None
    assert res["subscores"]["job_match"]["label"] == "Skills Breadth"
    assert res["contact"]["email"] == "priya.nair@example.com"
    assert "experience" in res["sections"]["detected"]


def test_rewrite_bullet_locally():
    raw = "Responsible for managing the customer onboarding portal"
    rewritten = rewrite_bullet_locally(raw, target_role="Product Manager")
    assert not rewritten.lower().startswith("responsible for")
    assert "Product Manager" in rewritten
    assert "[X%]" in rewritten


def test_empty_resume_raises():
    with pytest.raises(ValueError):
        analyze_resume("   ")
