"""Deterministic NLP, ATS compatibility, keyword matching, and bullet critique engine."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from .taxonomy import (
    ALL_KNOWN_SKILLS,
    CLICHE_BUZZWORDS,
    JD_STOPWORDS,
    SECTION_ALIASES,
    SKILL_ALIASES,
    SKILL_CATEGORIES,
    STRONG_ACTION_VERBS,
    WEAK_PHRASES,
)

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}\b")
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+/?", re.IGNORECASE)
GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_.-]+/?", re.IGNORECASE)
URL_RE = re.compile(r"(?:https?://)?(?:www\.)?[A-Za-z0-9-]+\.[A-Za-z]{2,}(?:/[^\s|,]*)?", re.IGNORECASE)

METRIC_RE = re.compile(
    r"(?:\$\s?\d[\d,]*(?:\.\d+)?(?:\s?[KMBkmb]\+?)?)"
    r"|(?:\d+(?:\.\d+)?\s?%)"
    r"|(?:\b\d+(?:\.\d+)?x\b)"
    r"|(?:\b\d{1,3}(?:,\d{3})+\+?\b)"
    r"|(?:\b\d+\+\s?(?:users|customers|engineers|clients|microservices|services|endpoints|repos|repositories|skus|queries|requests|team|people|members|projects|features|countries|markets)\b)"
    r"|(?:\b(?:reduced|cut|decreased|lowered|improved|increased|grew|boosted|accelerated|saved|scaled)\b[^.\n]{0,35}\b\d+(?:\.\d+)?\b)",
    re.IGNORECASE,
)

BULLET_PREFIX_RE = re.compile(r"^\s*(?:[-*•▪◦‣⁃]|\d+[.)])\s+(?P<text>.+)$")
PRONOUN_RE = re.compile(r"\b(?:I|me|my|mine|myself|we|our|ours)\b")


def _canonical_skill(term: str) -> str:
    low = term.lower().strip()
    return SKILL_ALIASES.get(low, low)


def _contains_term(text_lower: str, term: str) -> bool:
    escaped = re.escape(term.lower())
    pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
    return re.search(pattern, text_lower) is not None


def _extract_skills(text: str) -> dict[str, list[str]]:
    text_lower = text.lower()
    found_by_cat: dict[str, set[str]] = {}

    for raw_skill, category in ALL_KNOWN_SKILLS.items():
        if _contains_term(text_lower, raw_skill):
            canon = _canonical_skill(raw_skill)
            canon_cat = ALL_KNOWN_SKILLS.get(canon, category)
            found_by_cat.setdefault(canon_cat, set()).add(canon)

    return {
        cat: sorted(skills)
        for cat, skills in found_by_cat.items()
        if skills
    }


def _extract_domain_terms(job_description: str, limit: int = 20) -> list[str]:
    if not job_description.strip():
        return []
    tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9+#./-]{1,}", job_description.lower())
    filtered = [t.strip(".,/") for t in tokens if len(t) >= 3 and t not in JD_STOPWORDS]
    counts = Counter(filtered)

    # Filter out terms already covered by known skills so we highlight extra domain context
    known_flat = set(ALL_KNOWN_SKILLS.keys()) | set(SKILL_ALIASES.keys())
    ranked: list[str] = []
    for term, freq in counts.most_common(60):
        if term in known_flat or _canonical_skill(term) in known_flat:
            continue
        if freq >= 2 or len(ranked) < limit:
            ranked.append(term)
        if len(ranked) >= limit:
            break
    return ranked


def _detect_contact(text: str) -> dict[str, Any]:
    head = "\n".join(text.splitlines()[:15])
    email_match = EMAIL_RE.search(head) or EMAIL_RE.search(text)
    phone_match = PHONE_RE.search(head) or PHONE_RE.search(text)
    linkedin_match = LINKEDIN_RE.search(text)
    github_match = GITHUB_RE.search(text)

    portfolio = None
    for m in URL_RE.finditer(head):
        url = m.group(0)
        low = url.lower()
        if "linkedin.com" in low or "github.com" in low or "@" in low:
            continue
        if any(low.endswith(ext) for ext in (".com", ".io", ".dev", ".org", ".net", ".ai", ".me")):
            portfolio = url
            break

    missing: list[str] = []
    if not email_match:
        missing.append("Email address")
    if not phone_match:
        missing.append("Phone number")
    if not linkedin_match:
        missing.append("LinkedIn profile")
    if not (github_match or portfolio):
        missing.append("GitHub or portfolio link")

    present_count = 4 - len(missing)
    completeness_score = int(round((present_count / 4) * 100))

    return {
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0) if phone_match else None,
        "linkedin": linkedin_match.group(0) if linkedin_match else None,
        "github": github_match.group(0) if github_match else None,
        "portfolio": portfolio,
        "completeness_score": completeness_score,
        "missing": missing,
    }


def _detect_sections(lines: list[str]) -> dict[str, Any]:
    detected: list[str] = []
    positions: dict[str, int] = {}

    for idx, line in enumerate(lines):
        stripped = line.strip().strip(":").lower()
        if not stripped or len(stripped) > 45:
            continue
        # Remove markdown heading markers
        stripped = re.sub(r"^#+\s*", "", stripped)
        for canonical, aliases in SECTION_ALIASES.items():
            if stripped in aliases and canonical not in positions:
                detected.append(canonical)
                positions[canonical] = idx
                break

    # Fallback: check partial matches on uppercase/short heading lines
    for idx, line in enumerate(lines):
        raw = line.strip()
        if not raw or len(raw) > 40 or raw.startswith(("-", "*", "•")):
            continue
        low = raw.strip(":").lower()
        for canonical, aliases in SECTION_ALIASES.items():
            if canonical in positions:
                continue
            if any(low == a or low.startswith(a + " ") for a in aliases):
                detected.append(canonical)
                positions[canonical] = idx
                break

    recommended = ["summary", "experience", "skills", "education"]
    missing_recommended = [s for s in recommended if s not in positions]

    order_ok = True
    if "experience" in positions and "education" in positions and "summary" in positions:
        if positions["summary"] > positions["experience"]:
            order_ok = False

    return {
        "detected": detected,
        "missing_recommended": missing_recommended,
        "order_ok": order_ok,
    }


def _extract_bullets(lines: list[str]) -> list[str]:
    bullets: list[str] = []
    for line in lines:
        m = BULLET_PREFIX_RE.match(line)
        if m:
            content = m.group("text").strip()
            if len(content.split()) >= 3:
                bullets.append(content)
    return bullets


def rewrite_bullet_locally(bullet: str, target_role: str = "") -> str:
    """Produce a concrete STAR-oriented rewrite suggestion when no LLM key is used."""
    clean = bullet.strip().lstrip("-*• ").strip()
    if not clean:
        return ""

    rewritten = clean
    replacements = [
        (r"^(?:was\s+)?responsible\s+for\s+managing\s+", "Directed "),
        (r"^(?:was\s+)?responsible\s+for\s+developing\s+", "Engineered "),
        (r"^(?:was\s+)?responsible\s+for\s+building\s+", "Built "),
        (r"^(?:was\s+)?responsible\s+for\s+", "Owned "),
        (r"^duties\s+included\s+", "Delivered "),
        (r"^worked\s+on\s+", "Engineered "),
        (r"^helped\s+(?:with|to)\s+", "Collaborated to deliver "),
        (r"^assisted\s+(?:with|in)\s+", "Supported delivery of "),
        (r"^tasked\s+with\s+", "Executed "),
        (r"^attended\s+", "Contributed to "),
    ]
    for pattern, repl in replacements:
        new_text = re.sub(pattern, repl, rewritten, flags=re.IGNORECASE)
        if new_text != rewritten:
            rewritten = new_text
            break

    # Ensure gerund after replaced prefix reads naturally (e.g., "Directed managing" -> "Directed")
    rewritten = re.sub(r"^(Owned|Delivered|Engineered|Built|Executed)\s+([a-z]+)ing\b", lambda m: f"{m.group(1)} {m.group(2)}", rewritten)

    # Capitalize first character
    rewritten = rewritten[0].upper() + rewritten[1:]
    if not rewritten.endswith("."):
        rewritten += "."

    has_metric = METRIC_RE.search(rewritten) is not None
    if not has_metric:
        role_hint = f" for {target_role}" if target_role else ""
        rewritten = rewritten[:-1] + f", driving a [X%] improvement in [key metric / latency / adoption]{role_hint}."

    return rewritten


def _analyze_bullets(bullets: list[str], target_role: str = "") -> tuple[list[dict[str, Any]], dict[str, Any]]:
    analyzed: list[dict[str, Any]] = []
    quantified_count = 0
    strong_verb_count = 0
    opening_verbs: list[str] = []
    weak_found: list[dict[str, str]] = []

    for idx, bullet in enumerate(bullets, start=1):
        words = bullet.split()
        word_count = len(words)
        first_word = re.sub(r"[^a-zA-Z-]", "", words[0]).lower() if words else ""
        if first_word:
            opening_verbs.append(first_word)

        has_strong_verb = first_word in STRONG_ACTION_VERBS
        if has_strong_verb:
            strong_verb_count += 1

        has_metric = METRIC_RE.search(bullet) is not None
        if has_metric:
            quantified_count += 1

        issues: list[str] = []
        score = 65

        if has_strong_verb:
            score += 15
        else:
            issues.append(f"Starts with '{words[0]}' instead of a strong action verb.")

        if has_metric:
            score += 20
        else:
            issues.append("Lacks a measurable metric (%, $, scale, or time saved).")

        low = bullet.lower()
        for phrase, advice in WEAK_PHRASES:
            if phrase in low:
                score -= 20
                issues.append(advice)
                weak_found.append({"phrase": phrase, "line": bullet, "advice": advice})

        if word_count < 7:
            score -= 12
            issues.append("Too brief — add context on tools used or business impact.")
        elif word_count > 34:
            score -= 10
            issues.append(f"Long bullet ({word_count} words) — tighten to 12–28 words for scannability.")

        if PRONOUN_RE.search(bullet):
            score -= 8
            issues.append("Contains first-person pronouns; omit 'I/me/my/we' on resumes.")

        score = max(15, min(100, score))
        status = "strong" if score >= 80 else ("ok" if score >= 60 else "needs_work")

        analyzed.append({
            "index": idx,
            "original": bullet,
            "score": score,
            "status": status,
            "issues": issues,
            "suggested_rewrite": rewrite_bullet_locally(bullet, target_role) if issues else bullet,
        })

    verb_counts = Counter(opening_verbs)
    repeated_verbs = [
        {"verb": verb, "count": cnt}
        for verb, cnt in verb_counts.most_common()
        if cnt >= 3
    ]

    bullet_count = len(bullets)
    tone_summary = {
        "strong_verb_count": strong_verb_count,
        "strong_verb_ratio": round(strong_verb_count / bullet_count, 2) if bullet_count else 0.0,
        "repeated_opening_verbs": repeated_verbs,
        "weak_phrases_found": weak_found,
        "quantified_count": quantified_count,
    }
    return analyzed, tone_summary


def _letter_grade(score: int) -> str:
    if score >= 93:
        return "A+"
    if score >= 85:
        return "A"
    if score >= 78:
        return "B+"
    if score >= 70:
        return "B"
    if score >= 58:
        return "C"
    return "D"


def analyze_resume(
    resume_text: str,
    job_description: str = "",
    target_role: str = "",
) -> dict[str, Any]:
    """Run full ATS, keyword, tone, structure, and bullet-level resume analysis."""
    cleaned_resume = resume_text.strip()
    if not cleaned_resume:
        raise ValueError("Resume text cannot be empty.")

    lines = [ln for ln in cleaned_resume.splitlines() if ln.strip()]
    words = re.findall(r"\S+", cleaned_resume)
    word_count = len(words)

    contact = _detect_contact(cleaned_resume)
    sections = _detect_sections(lines)
    bullets = _extract_bullets(lines)
    bullet_analysis, tone_summary = _analyze_bullets(bullets, target_role=target_role)

    # Fallback quantification scan across all lines if resume lacks bullet markers
    if bullets:
        quantified_bullets = tone_summary["quantified_count"]
        quantified_ratio = quantified_bullets / len(bullets)
        avg_bullet_words = round(sum(len(b.split()) for b in bullets) / len(bullets), 1)
    else:
        metric_lines = sum(1 for ln in lines if METRIC_RE.search(ln))
        quantified_bullets = metric_lines
        quantified_ratio = metric_lines / max(1, len(lines))
        avg_bullet_words = 0.0

    # Clichés & pronouns
    resume_lower = cleaned_resume.lower()
    cliches_found = sorted(c for c in CLICHE_BUZZWORDS if _contains_term(resume_lower, c))
    first_person_count = len(PRONOUN_RE.findall(cleaned_resume))

    # Skill extraction & JD comparison
    resume_skills = _extract_skills(cleaned_resume)
    resume_skill_set = {s for group in resume_skills.values() for s in group}

    jd_clean = job_description.strip()
    has_jd = bool(jd_clean)
    matched_skills: list[dict[str, str]] = []
    missing_skills: list[dict[str, str]] = []
    matched_domain_terms: list[str] = []
    missing_domain_terms: list[str] = []
    match_percentage: int | None = None

    if has_jd:
        jd_skills = _extract_skills(jd_clean)
        jd_skill_list = [
            (skill, cat)
            for cat, skills in jd_skills.items()
            for skill in skills
        ]
        for skill, cat in jd_skill_list:
            if skill in resume_skill_set:
                matched_skills.append({"skill": skill, "category": cat})
            else:
                freq = len(re.findall(rf"(?<![a-z0-9]){re.escape(skill)}(?![a-z0-9])", jd_clean.lower()))
                missing_skills.append({
                    "skill": skill,
                    "category": cat,
                    "priority": "high" if freq >= 2 else "medium",
                })

        domain_terms = _extract_domain_terms(jd_clean, limit=18)
        for term in domain_terms:
            if _contains_term(resume_lower, term):
                matched_domain_terms.append(term)
            else:
                missing_domain_terms.append(term)

        total_jd_signals = len(jd_skill_list) * 2 + len(domain_terms)
        matched_signals = len(matched_skills) * 2 + len(matched_domain_terms)
        if total_jd_signals > 0:
            match_percentage = int(round((matched_signals / total_jd_signals) * 100))
        else:
            match_percentage = 70

    # Subscore 1: ATS Readiness (0-100)
    ats_score = 35
    ats_score += int(round(contact["completeness_score"] * 0.25))  # up to +25
    detected_core = len([s for s in ("experience", "skills", "education") if s in sections["detected"]])
    ats_score += detected_core * 10  # up to +30
    if "summary" in sections["detected"]:
        ats_score += 5
    if 300 <= word_count <= 950:
        ats_score += 5
    elif word_count < 180 or word_count > 1300:
        ats_score -= 10
    if not bullets:
        ats_score -= 12
    ats_score = max(10, min(100, ats_score))

    # Subscore 2: Impact & Quantification (0-100)
    if bullets:
        impact_score = int(round(35 + min(1.0, quantified_ratio / 0.65) * 45 + min(1.0, tone_summary["strong_verb_ratio"] / 0.85) * 20))
    else:
        impact_score = int(round(25 + min(1.0, quantified_ratio / 0.4) * 40))
    impact_score = max(10, min(100, impact_score))

    # Subscore 3: Job Match (or Skills Depth if no JD)
    if has_jd and match_percentage is not None:
        job_match_score = max(15, min(100, match_percentage))
        job_match_label = "Job & Keyword Match"
        job_match_summary = f"Matched {len(matched_skills)} of {len(matched_skills) + len(missing_skills)} target skills from the job description."
    else:
        total_skills = len(resume_skill_set)
        job_match_score = max(25, min(95, 35 + total_skills * 4))
        job_match_label = "Skills Breadth"
        job_match_summary = f"Detected {total_skills} recognized skills across {len(resume_skills)} categories (add a Job Description for targeted matching)."

    # Subscore 4: Clarity & Structure (0-100)
    clarity_score = 88
    clarity_score -= len(tone_summary["weak_phrases_found"]) * 8
    clarity_score -= len(cliches_found) * 6
    clarity_score -= min(18, first_person_count * 4)
    clarity_score -= len(tone_summary["repeated_opening_verbs"]) * 4
    if bullets and (avg_bullet_words > 32 or avg_bullet_words < 7):
        clarity_score -= 8
    if not sections["order_ok"]:
        clarity_score -= 6
    clarity_score = max(15, min(100, clarity_score))

    overall_score = int(round(
        ats_score * 0.25
        + impact_score * 0.30
        + job_match_score * 0.25
        + clarity_score * 0.20
    ))

    # Prioritized Recommendations
    recommendations: list[dict[str, str]] = []

    if contact["missing"]:
        recommendations.append({
            "priority": "high",
            "category": "Contact & Header",
            "title": "Complete your contact header",
            "detail": f"Missing: {', '.join(contact['missing'])}. Recruiters and ATS parsers expect direct links and contact info at the top.",
            "potential_gain": "+4–6 pts",
        })

    if sections["missing_recommended"]:
        recommendations.append({
            "priority": "high",
            "category": "ATS Structure",
            "title": "Add standard ATS section headings",
            "detail": f"Could not clearly detect: {', '.join(s.title() for s in sections['missing_recommended'])}. Use conventional headings so parsers classify your history accurately.",
            "potential_gain": "+6–10 pts",
        })

    if not bullets:
        recommendations.append({
            "priority": "high",
            "category": "Formatting",
            "title": "Use concise bullet points for experience",
            "detail": "No standard bullet points ('-' or '•') were detected. Convert dense paragraphs into 3–5 impact bullets per role.",
            "potential_gain": "+8–12 pts",
        })
    elif quantified_ratio < 0.5:
        recommendations.append({
            "priority": "high",
            "category": "Impact & Metrics",
            "title": "Quantify more accomplishments",
            "detail": f"Only {quantified_bullets} of {len(bullets)} bullets ({int(quantified_ratio * 100)}%) contain measurable metrics. Add numbers (%, $, latency, users, scale) to at least 60% of bullets.",
            "potential_gain": "+10–15 pts",
        })

    if has_jd and missing_skills:
        top_missing = [m["skill"] for m in sorted(missing_skills, key=lambda x: x["priority"] != "high")[:8]]
        recommendations.append({
            "priority": "high",
            "category": "Keyword Gap",
            "title": "Incorporate missing target job skills",
            "detail": f"The job description emphasizes these skills not found in your resume: {', '.join(top_missing)}. Add them truthfully in your Skills and Experience sections.",
            "potential_gain": "+8–14 pts",
        })

    if tone_summary["weak_phrases_found"]:
        phrases = ", ".join(sorted({w["phrase"] for w in tone_summary["weak_phrases_found"]}))
        recommendations.append({
            "priority": "medium",
            "category": "Action Language",
            "title": "Eliminate passive responsibility phrases",
            "detail": f"Found weak phrasing ({phrases}). Lead bullets with ownership verbs like Architected, Delivered, Reduced, or Scaled.",
            "potential_gain": "+4–8 pts",
        })

    if cliches_found:
        recommendations.append({
            "priority": "medium",
            "category": "Clarity",
            "title": "Replace generic buzzwords with proof",
            "detail": f"Detected clichés: {', '.join(cliches_found)}. Replace subjective traits with concrete achievements.",
            "potential_gain": "+3–6 pts",
        })

    if first_person_count > 0:
        recommendations.append({
            "priority": "low",
            "category": "Tone",
            "title": "Remove first-person pronouns",
            "detail": f"Found {first_person_count} first-person pronoun(s) ('I', 'my', 'we'). Standard resumes use implied first-person action verbs.",
            "potential_gain": "+2–4 pts",
        })

    if word_count < 280:
        recommendations.append({
            "priority": "medium",
            "category": "Content Depth",
            "title": "Expand technical and impact detail",
            "detail": f"At {word_count} words, your resume may be too sparse for senior screening. Aim for 400–750 words for 1 page or 650–950 for 2 pages.",
            "potential_gain": "+5–8 pts",
        })
    elif word_count > 1050:
        recommendations.append({
            "priority": "low",
            "category": "Brevity",
            "title": "Tighten resume length for scannability",
            "detail": f"Your resume is {word_count} words. Trim older or redundant bullets so key achievements stand out in a 10-second recruiter scan.",
            "potential_gain": "+3–5 pts",
        })

    if not recommendations:
        recommendations.append({
            "priority": "low",
            "category": "Polish",
            "title": "Tailor summary to each application",
            "detail": "Your baseline structure and metrics are strong. Mirror the exact phrasing of each target job's top 3 priorities in your summary.",
            "potential_gain": "+2–4 pts",
        })

    if overall_score >= 85:
        verdict = "Strong, ATS-ready resume with clear measurable impact."
    elif overall_score >= 70:
        verdict = "Solid foundation — targeted metrics and keyword alignment will push it into the top tier."
    elif overall_score >= 55:
        verdict = "Needs stronger quantification, action verbs, and ATS keyword coverage."
    else:
        verdict = "Major structural and impact improvements recommended before applying."

    return {
        "overall_score": overall_score,
        "grade": _letter_grade(overall_score),
        "verdict": verdict,
        "target_role": target_role or None,
        "subscores": {
            "ats_readiness": {
                "score": ats_score,
                "label": "ATS Readiness",
                "weight": 0.25,
                "summary": f"Detected {len(sections['detected'])} sections and {contact['completeness_score']}% header completeness.",
            },
            "impact_metrics": {
                "score": impact_score,
                "label": "Impact & Metrics",
                "weight": 0.30,
                "summary": (
                    f"{quantified_bullets}/{len(bullets)} bullets include measurable metrics."
                    if bullets
                    else "Add bullet points with quantified results."
                ),
            },
            "job_match": {
                "score": job_match_score,
                "label": job_match_label,
                "weight": 0.25,
                "summary": job_match_summary,
            },
            "clarity_structure": {
                "score": clarity_score,
                "label": "Clarity & Tone",
                "weight": 0.20,
                "summary": f"{len(tone_summary['weak_phrases_found'])} weak phrases and {len(cliches_found)} clichés detected.",
            },
        },
        "stats": {
            "word_count": word_count,
            "line_count": len(lines),
            "bullet_count": len(bullets),
            "quantified_bullets": quantified_bullets,
            "quantified_ratio": round(quantified_ratio, 2),
            "avg_bullet_words": avg_bullet_words,
            "estimated_read_time_sec": max(10, int(round(word_count / 3.8))),
            "estimated_pages": round(max(0.5, word_count / 480.0), 1),
        },
        "contact": contact,
        "sections": sections,
        "keywords": {
            "has_job_description": has_jd,
            "match_percentage": match_percentage,
            "resume_skills": resume_skills,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "matched_domain_terms": matched_domain_terms,
            "missing_domain_terms": missing_domain_terms,
        },
        "tone_audit": {
            "strong_verb_count": tone_summary["strong_verb_count"],
            "strong_verb_ratio": tone_summary["strong_verb_ratio"],
            "repeated_opening_verbs": tone_summary["repeated_opening_verbs"],
            "weak_phrases_found": tone_summary["weak_phrases_found"],
            "cliches_found": cliches_found,
            "first_person_pronouns": first_person_count,
        },
        "bullet_analysis": bullet_analysis,
        "recommendations": recommendations,
        "mode": "local",
    }
