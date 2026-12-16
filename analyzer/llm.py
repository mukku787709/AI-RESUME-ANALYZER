"""Zero-dependency LLM client supporting Google Gemini and OpenAI-compatible APIs."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any


class LLMError(Exception):
    """Raised when an external LLM API request fails."""


DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"


def resolve_provider_config(
    requested_provider: str = "auto",
    api_key: str = "",
    model: str = "",
    base_url: str = "",
) -> dict[str, str]:
    """Resolve effective AI provider, API key, and model from request + environment."""
    provider = (requested_provider or "auto").strip().lower()
    key = (api_key or "").strip()

    if provider == "local":
        return {"provider": "local", "api_key": "", "model": "", "base_url": ""}

    if provider == "auto":
        if key:
            # Infer provider from key prefix if user passed a key without picking provider
            provider = "gemini" if key.startswith("AIza") else "openai"
        elif os.environ.get("GEMINI_API_KEY"):
            provider = "gemini"
            key = os.environ["GEMINI_API_KEY"].strip()
        elif os.environ.get("OPENAI_API_KEY"):
            provider = "openai"
            key = os.environ["OPENAI_API_KEY"].strip()
        else:
            return {"provider": "local", "api_key": "", "model": "", "base_url": ""}

    if provider == "gemini":
        effective_key = key or os.environ.get("GEMINI_API_KEY", "").strip()
        if not effective_key:
            return {"provider": "local", "api_key": "", "model": "", "base_url": ""}
        return {
            "provider": "gemini",
            "api_key": effective_key,
            "model": (model or os.environ.get("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL).strip(),
            "base_url": "",
        }

    if provider == "openai":
        effective_key = key or os.environ.get("OPENAI_API_KEY", "").strip()
        if not effective_key:
            return {"provider": "local", "api_key": "", "model": "", "base_url": ""}
        effective_base = (base_url or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").strip().rstrip("/")
        return {
            "provider": "openai",
            "api_key": effective_key,
            "model": (model or os.environ.get("OPENAI_MODEL") or DEFAULT_OPENAI_MODEL).strip(),
            "base_url": effective_base,
        }

    return {"provider": "local", "api_key": "", "model": "", "base_url": ""}


def _parse_json_response(raw_text: str) -> dict[str, Any]:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if match:
            try:
                parsed = json.loads(match.group(0))
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass
    raise LLMError("LLM returned non-JSON output that could not be parsed.")


def _call_gemini(prompt: str, api_key: str, model: str) -> dict[str, Any]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "responseMimeType": "application/json",
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_detail = exc.read().decode("utf-8", errors="ignore")[:300]
        raise LLMError(f"Gemini API HTTP {exc.code}: {err_detail}") from exc
    except urllib.error.URLError as exc:
        raise LLMError(f"Gemini API connection error: {exc.reason}") from exc

    try:
        text = body["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError("Unexpected Gemini API response structure.") from exc
    return _parse_json_response(text)


def _call_openai(prompt: str, api_key: str, model: str, base_url: str) -> dict[str, Any]:
    url = f"{base_url}/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.3,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": "You are an expert technical recruiter, hiring manager, and ATS resume coach. Always respond with valid JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_detail = exc.read().decode("utf-8", errors="ignore")[:300]
        raise LLMError(f"OpenAI API HTTP {exc.code}: {err_detail}") from exc
    except urllib.error.URLError as exc:
        raise LLMError(f"OpenAI API connection error: {exc.reason}") from exc

    try:
        text = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError("Unexpected OpenAI API response structure.") from exc
    return _parse_json_response(text)


def _dispatch_llm(prompt: str, config: dict[str, str]) -> dict[str, Any]:
    if config["provider"] == "gemini":
        return _call_gemini(prompt, config["api_key"], config["model"])
    if config["provider"] == "openai":
        return _call_openai(prompt, config["api_key"], config["model"], config["base_url"])
    raise LLMError("No external AI provider configured.")


def generate_ai_insights(
    resume_text: str,
    job_description: str,
    target_role: str,
    local_analysis: dict[str, Any],
    config: dict[str, str],
) -> dict[str, Any]:
    """Generate deep qualitative resume feedback and tailored rewrites via LLM."""
    weak_bullets = [
        b["original"]
        for b in local_analysis.get("bullet_analysis", [])
        if b.get("status") != "strong"
    ][:5]
    missing_skills = [
        m["skill"] for m in local_analysis.get("keywords", {}).get("missing_skills", [])[:10]
    ]

    prompt = f"""Analyze the following resume and return a JSON object with this exact schema:
{{
  "executive_summary": "2-3 concise sentences summarizing overall competitiveness and highest-leverage next step.",
  "role_fit": {{
    "fit_level": "Strong | Moderate | Stretch",
    "reasoning": "2 sentences explaining alignment and seniority fit.",
    "strengths": ["3 concrete strengths directly evidenced in the resume"],
    "gaps": ["2-4 concrete gaps or risks relative to the target role"]
  }},
  "tailored_summary": "A sharp 2-3 sentence professional summary rewritten specifically for this candidate and target role (no clichés, no first-person pronouns).",
  "bullet_rewrites": [
    {{
      "original": "exact bullet from resume",
      "improved": "STAR-method rewrite with strong action verb and realistic metric placeholders [X%] only where numbers are missing",
      "why": "1 sentence explaining why the rewrite is stronger"
    }}
  ],
  "interview_questions": [
    {{
      "question": "likely behavioral or technical interview question based on resume + gaps",
      "focus": "what the interviewer is probing"
    }}
  ]
}}

Target Role: {target_role or "Not specified"}
Local ATS Score: {local_analysis.get("overall_score")}/100
Detected Missing Skills: {", ".join(missing_skills) if missing_skills else "None"}
Bullets Needing Improvement: {json.dumps(weak_bullets)}

Job Description:
{job_description[:3500] if job_description.strip() else "Not provided — evaluate against general industry bar for the candidate's apparent role."}

Resume:
{resume_text[:7000]}
"""
    return _dispatch_llm(prompt, config)


def rewrite_bullet_with_ai(
    bullet: str,
    target_role: str,
    job_description: str,
    config: dict[str, str],
) -> dict[str, Any]:
    """Rewrite a single resume bullet using the configured LLM."""
    prompt = f"""Rewrite this resume bullet point for maximum recruiter and ATS impact using the STAR method (Action Verb + Task/Tech + Measurable Impact). Keep claims truthful and use bracketed placeholders like [X%] only if the original lacks numbers.

Target Role: {target_role or "Not specified"}
Job Context: {job_description[:1200] if job_description.strip() else "General industry standard"}
Original Bullet: {bullet}

Return strict JSON:
{{
  "improved": "best single rewrite",
  "alternatives": ["impact-focused variant", "concise 1-line variant"],
  "rationale": "1-2 sentences explaining the improvements"
}}"""
    return _dispatch_llm(prompt, config)
