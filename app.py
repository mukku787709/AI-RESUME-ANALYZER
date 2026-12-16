"""Flask web server and REST API for the AI Resume Analyzer."""

from __future__ import annotations

import json
import os
from typing import Any

from flask import Flask, Response, jsonify, render_template, request

from analyzer.engine import analyze_resume, rewrite_bullet_locally
from analyzer.exporter import analysis_to_markdown
from analyzer.llm import (
    LLMError,
    generate_ai_insights,
    resolve_provider_config,
    rewrite_bullet_with_ai,
)
from analyzer.parser import ResumeParseError, extract_resume_text
from analyzer.samples import SAMPLES


def create_app() -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB upload cap

    @app.get("/")
    def index() -> str:
        return render_template("index.html")

    @app.get("/api/health")
    def health() -> Any:
        return jsonify({
            "status": "ok",
            "env_providers": {
                "gemini": bool(os.environ.get("GEMINI_API_KEY")),
                "openai": bool(os.environ.get("OPENAI_API_KEY")),
            },
        })

    @app.get("/api/samples")
    def get_samples() -> Any:
        return jsonify({"samples": SAMPLES})

    @app.post("/api/extract")
    def extract_file() -> Any:
        if "file" not in request.files:
            return jsonify({"error": "No file part provided under field 'file'."}), 400
        file = request.files["file"]
        if not file or not file.filename:
            return jsonify({"error": "No file selected."}), 400
        try:
            doc = extract_resume_text(file.filename, file.read())
            return jsonify({
                "text": doc.text,
                "filename": doc.filename,
                "extension": doc.extension,
                "method": doc.method,
                "char_count": doc.char_count,
                "word_count": doc.word_count,
            })
        except ResumeParseError as exc:
            return jsonify({"error": str(exc)}), 400

    @app.post("/api/analyze")
    def analyze() -> Any:
        resume_text = ""
        job_description = ""
        target_role = ""
        ai_provider = "auto"
        api_key = ""
        model = ""
        base_url = ""
        extraction_meta: dict[str, Any] | None = None

        if request.content_type and "multipart/form-data" in request.content_type:
            form = request.form
            resume_text = form.get("resume_text", "")
            job_description = form.get("job_description", "")
            target_role = form.get("target_role", "")
            ai_provider = form.get("ai_provider", "auto")
            api_key = form.get("api_key", "")
            model = form.get("model", "")
            base_url = form.get("base_url", "")

            if "file" in request.files and request.files["file"].filename:
                file = request.files["file"]
                try:
                    doc = extract_resume_text(file.filename, file.read())
                    resume_text = doc.text
                    extraction_meta = {
                        "filename": doc.filename,
                        "method": doc.method,
                        "word_count": doc.word_count,
                    }
                except ResumeParseError as exc:
                    return jsonify({"error": str(exc)}), 400
        else:
            data = request.get_json(silent=True) or {}
            resume_text = str(data.get("resume_text", ""))
            job_description = str(data.get("job_description", ""))
            target_role = str(data.get("target_role", ""))
            ai_provider = str(data.get("ai_provider", "auto"))
            api_key = str(data.get("api_key", ""))
            model = str(data.get("model", ""))
            base_url = str(data.get("base_url", ""))

        if not resume_text.strip():
            return jsonify({"error": "Please upload a resume file or paste resume text to analyze."}), 400

        report = analyze_resume(
            resume_text=resume_text,
            job_description=job_description,
            target_role=target_role,
        )
        if extraction_meta:
            report["extraction"] = extraction_meta

        provider_cfg = resolve_provider_config(
            requested_provider=ai_provider,
            api_key=api_key,
            model=model,
            base_url=base_url,
        )

        if provider_cfg["provider"] != "local":
            try:
                ai_insights = generate_ai_insights(
                    resume_text=resume_text,
                    job_description=job_description,
                    target_role=target_role,
                    local_analysis=report,
                    config=provider_cfg,
                )
                report["ai_insights"] = ai_insights
                report["mode"] = "ai"
                report["ai_provider"] = provider_cfg["provider"]
                report["ai_model"] = provider_cfg["model"]
            except LLMError as exc:
                report["ai_error"] = str(exc)
                report["mode"] = "local"

        return jsonify(report)

    @app.post("/api/rewrite-bullet")
    def rewrite_bullet() -> Any:
        data = request.get_json(silent=True) or {}
        bullet = str(data.get("bullet", "")).strip()
        if not bullet:
            return jsonify({"error": "Please provide a bullet point to rewrite."}), 400

        target_role = str(data.get("target_role", ""))
        job_description = str(data.get("job_description", ""))
        provider_cfg = resolve_provider_config(
            requested_provider=str(data.get("ai_provider", "auto")),
            api_key=str(data.get("api_key", "")),
            model=str(data.get("model", "")),
            base_url=str(data.get("base_url", "")),
        )

        if provider_cfg["provider"] != "local":
            try:
                res = rewrite_bullet_with_ai(bullet, target_role, job_description, provider_cfg)
                res["mode"] = "ai"
                res["ai_provider"] = provider_cfg["provider"]
                return jsonify(res)
            except LLMError as exc:
                local_rewrite = rewrite_bullet_locally(bullet, target_role)
                return jsonify({
                    "improved": local_rewrite,
                    "alternatives": [local_rewrite],
                    "rationale": f"AI rewrite unavailable ({exc}); generated deterministic STAR template instead.",
                    "mode": "local",
                })

        local_rewrite = rewrite_bullet_locally(bullet, target_role)
        return jsonify({
            "improved": local_rewrite,
            "alternatives": [local_rewrite],
            "rationale": "Strengthened opening verb and ensured measurable impact structure.",
            "mode": "local",
        })

    @app.post("/api/export")
    def export_report() -> Any:
        data = request.get_json(silent=True) or {}
        report = data.get("report")
        fmt = str(data.get("format", "markdown")).lower()
        if not isinstance(report, dict) or "overall_score" not in report:
            return jsonify({"error": "Invalid analysis report payload."}), 400

        if fmt == "json":
            return Response(
                json.dumps(report, indent=2),
                mimetype="application/json",
                headers={"Content-Disposition": "attachment; filename=resume-analysis.json"},
            )

        md = analysis_to_markdown(report)
        return Response(
            md,
            mimetype="text/markdown; charset=utf-8",
            headers={"Content-Disposition": "attachment; filename=resume-analysis.md"},
        )

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5050"))
    app.run(host="127.0.0.1", port=port, debug=False)
