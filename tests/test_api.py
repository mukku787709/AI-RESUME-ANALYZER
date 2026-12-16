"""Flask API integration tests (including mocked LLM flow)."""

import io
import json
from unittest.mock import patch

import pytest

from app import create_app


@pytest.fixture()
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_index_and_health_and_samples(client):
    res_index = client.get("/")
    assert res_index.status_code == 200
    assert b"AI Resume Analyzer" in res_index.data

    res_health = client.get("/api/health")
    assert res_health.status_code == 200
    assert res_health.get_json()["status"] == "ok"

    res_samples = client.get("/api/samples")
    assert res_samples.status_code == 200
    samples = res_samples.get_json()["samples"]
    assert len(samples) == 3


def test_extract_endpoint_txt_and_error(client):
    res = client.post(
        "/api/extract",
        data={"file": (io.BytesIO(b"Jane Doe\n- Built Python microservices\n"), "resume.txt")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    payload = res.get_json()
    assert payload["word_count"] == 6

    bad = client.post(
        "/api/extract",
        data={"file": (io.BytesIO(b"123"), "resume.png")},
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400


def test_analyze_local_and_export(client):
    res = client.post(
        "/api/analyze",
        json={
            "resume_text": (
                "Alex Rivera\nalex@example.com | (415) 555-0192 | linkedin.com/in/alex\n\n"
                "EXPERIENCE\n- Built Python FastAPI services reducing latency by 40%.\n\n"
                "SKILLS\nPython, FastAPI, Docker\n\nEDUCATION\nB.S. Computer Science"
            ),
            "job_description": "Looking for Python, FastAPI, Docker, and Kubernetes experience.",
            "target_role": "Backend Engineer",
            "ai_provider": "local",
        },
    )
    assert res.status_code == 200
    report = res.get_json()
    assert report["mode"] == "local"
    assert 0 <= report["overall_score"] <= 100

    md_res = client.post("/api/export", json={"report": report, "format": "markdown"})
    assert md_res.status_code == 200
    assert b"# AI Resume Analysis Report" in md_res.data

    json_res = client.post("/api/export", json={"report": report, "format": "json"})
    assert json_res.status_code == 200
    parsed = json.loads(json_res.data.decode("utf-8"))
    assert parsed["overall_score"] == report["overall_score"]


def test_analyze_with_mocked_gemini_llm(client):
    mock_ai_payload = {
        "executive_summary": "Strong backend profile with measurable latency impact.",
        "role_fit": {
            "fit_level": "Strong",
            "reasoning": "Core Python and FastAPI match the job requirements.",
            "strengths": ["Quantified latency reduction", "Modern Python stack"],
            "gaps": ["Add Kubernetes deployment experience"],
        },
        "tailored_summary": "Backend Engineer specializing in Python and FastAPI microservices.",
        "bullet_rewrites": [
            {
                "original": "Built Python FastAPI services reducing latency by 40%.",
                "improved": "Architected Python FastAPI microservices, cutting p95 latency by 40%.",
                "why": "Stronger ownership verb and clearer latency scope.",
            }
        ],
        "interview_questions": [
            {"question": "How did you measure the 40% latency reduction?", "focus": "Observability"}
        ],
    }

    with patch("analyzer.llm._call_gemini", return_value=mock_ai_payload) as mock_call:
        res = client.post(
            "/api/analyze",
            json={
                "resume_text": "EXPERIENCE\n- Built Python FastAPI services reducing latency by 40%.",
                "job_description": "Python FastAPI Kubernetes",
                "ai_provider": "gemini",
                "api_key": "AIzaFakeTestKey",
            },
        )
        assert res.status_code == 200
        data = res.get_json()
        assert data["mode"] == "ai"
        assert data["ai_provider"] == "gemini"
        assert data["ai_insights"]["role_fit"]["fit_level"] == "Strong"
        assert mock_call.called


def test_rewrite_bullet_endpoint(client):
    res = client.post(
        "/api/rewrite-bullet",
        json={
            "bullet": "Worked on backend APIs in Python",
            "target_role": "Backend Engineer",
            "ai_provider": "local",
        },
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["mode"] == "local"
    assert "Engineered" in data["improved"]
