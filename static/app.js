(() => {
  const $ = (id) => document.getElementById(id);

  const state = {
    report: null,
    samples: [],
    envProviders: { gemini: false, openai: false },
  };

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(msg) {
    const el = $("toast");
    el.textContent = msg;
    el.classList.remove("hidden");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => el.classList.add("hidden"), 2600);
  }

  function showError(msg) {
    const el = $("errorBanner");
    if (!msg) {
      el.classList.add("hidden");
      el.textContent = "";
      return;
    }
    el.textContent = msg;
    el.classList.remove("hidden");
  }

  function countWords(text) {
    const trimmed = text.trim();
    return trimmed ? trimmed.split(/\s+/).length : 0;
  }

  function updateCounters() {
    $("resumeCounter").textContent = `${countWords($("resumeText").value)} words`;
    $("jdCounter").textContent = `${countWords($("jobDescription").value)} words`;
  }

  function getAiSettings() {
    return {
      ai_provider: $("aiProviderSelect").value,
      api_key: $("apiKeyInput").value.trim(),
      model: $("modelInput").value.trim(),
      base_url: $("baseUrlInput").value.trim(),
    };
  }

  function saveAiSettings() {
    const cfg = getAiSettings();
    sessionStorage.setItem("resume_analyzer_ai", JSON.stringify(cfg));
    refreshProviderBadge();
  }

  function loadAiSettings() {
    try {
      const saved = JSON.parse(sessionStorage.getItem("resume_analyzer_ai") || "null");
      if (saved) {
        if (saved.ai_provider) $("aiProviderSelect").value = saved.ai_provider;
        if (saved.api_key) $("apiKeyInput").value = saved.api_key;
        if (saved.model) $("modelInput").value = saved.model;
        if (saved.base_url) $("baseUrlInput").value = saved.base_url;
      }
    } catch {
      // Ignore storage parse errors
    }
    refreshProviderBadge();
  }

  function refreshProviderBadge() {
    const badge = $("providerStatusBadge");
    const cfg = getAiSettings();
    const hasEnvAi = state.envProviders.gemini || state.envProviders.openai;

    if (cfg.ai_provider === "local") {
      badge.textContent = "Local ATS Engine";
      badge.className = "status-pill status-local";
      return;
    }

    if (cfg.api_key || hasEnvAi) {
      const label = cfg.ai_provider === "gemini"
        ? "Gemini AI + ATS"
        : cfg.ai_provider === "openai"
          ? "OpenAI + ATS"
          : "AI + ATS Ready";
      badge.textContent = label;
      badge.className = "status-pill status-ai";
    } else {
      badge.textContent = "Local ATS Engine Ready";
      badge.className = "status-pill status-local";
    }
  }

  function scoreColor(score) {
    if (score >= 80) return "#10b981";
    if (score >= 65) return "#f59e0b";
    return "#ef4444";
  }

  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      showToast("Copied to clipboard");
    } catch {
      showToast("Copy failed — select and copy manually");
    }
  }

  async function init() {
    loadAiSettings();
    updateCounters();

    try {
      const [healthRes, samplesRes] = await Promise.all([
        fetch("/api/health"),
        fetch("/api/samples"),
      ]);
      if (healthRes.ok) {
        const health = await healthRes.json();
        state.envProviders = health.env_providers || {};
        refreshProviderBadge();
      }
      if (samplesRes.ok) {
        const data = await samplesRes.json();
        state.samples = data.samples || [];
        renderSamplePills();
      }
    } catch {
      // Non-blocking initialization
    }
  }

  function renderSamplePills() {
    const bar = $("sampleBar");
    bar.innerHTML = '<span class="sample-label">Try sample:</span>';
    state.samples.forEach((sample) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sample-pill";
      btn.textContent = sample.title;
      btn.addEventListener("click", () => {
        $("resumeText").value = sample.resume_text;
        $("jobDescription").value = sample.job_description;
        $("targetRoleInput").value = sample.target_role || "";
        $("uploadStatus").classList.add("hidden");
        updateCounters();
        showError("");
        runAnalysis();
      });
      bar.appendChild(btn);
    });
  }

  async function handleFileUpload(file) {
    if (!file) return;
    showError("");
    const statusEl = $("uploadStatus");
    statusEl.textContent = `Extracting text from ${file.name}...`;
    statusEl.classList.remove("hidden");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("/api/extract", { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.error || "Failed to extract file.");
      }
      $("resumeText").value = data.text;
      updateCounters();
      statusEl.textContent = `Loaded ${data.filename} (${data.word_count} words via ${data.method})`;
      showToast(`Extracted ${data.word_count} words from ${data.filename}`);
    } catch (err) {
      statusEl.classList.add("hidden");
      showError(err.message);
    }
  }

  function setAnalyzing(loading) {
    const btn = $("analyzeBtn");
    btn.disabled = loading;
    btn.querySelector(".btn-label").textContent = loading ? "Analyzing..." : "Analyze Resume";
    btn.querySelector(".spinner").classList.toggle("hidden", !loading);
  }

  async function runAnalysis() {
    const resumeText = $("resumeText").value.trim();
    if (!resumeText) {
      showError("Please upload a resume file or paste resume text first.");
      return;
    }

    showError("");
    setAnalyzing(true);

    try {
      const payload = {
        resume_text: resumeText,
        job_description: $("jobDescription").value,
        target_role: $("targetRoleInput").value.trim(),
        ...getAiSettings(),
      };
      const res = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.error || "Analysis failed.");
      }
      state.report = data;
      renderReport(data);
    } catch (err) {
      showError(err.message);
    } finally {
      setAnalyzing(false);
    }
  }

  function renderReport(report) {
    $("emptyState").classList.add("hidden");
    $("resultsContainer").classList.remove("hidden");

    // Score Ring
    const score = report.overall_score || 0;
    const circumference = 2 * Math.PI * 52;
    const offset = circumference - (score / 100) * circumference;
    const ring = $("scoreRingFill");
    ring.style.strokeDasharray = String(circumference);
    ring.style.strokeDashoffset = String(offset);
    ring.style.stroke = scoreColor(score);

    $("overallScoreValue").textContent = score;
    $("overallGradeBadge").textContent = `Grade ${report.grade}`;

    const modeBadge = $("analysisModeBadge");
    if (report.mode === "ai") {
      modeBadge.textContent = `AI (${report.ai_provider}) + ATS Engine`;
      modeBadge.className = "badge badge-success";
    } else {
      modeBadge.textContent = "Local ATS + NLP Engine";
      modeBadge.className = "badge badge-info";
    }

    const roleBadge = $("targetRoleBadge");
    if (report.target_role) {
      roleBadge.textContent = report.target_role;
      roleBadge.classList.remove("hidden");
    } else {
      roleBadge.classList.add("hidden");
    }

    const aiWarn = $("aiWarningBanner");
    if (report.ai_error) {
      aiWarn.textContent = `External AI call fell back to Local ATS Engine: ${report.ai_error}`;
      aiWarn.classList.remove("hidden");
    } else {
      aiWarn.classList.add("hidden");
    }

    $("verdictText").textContent = report.verdict;

    const s = report.stats;
    $("quickStats").innerHTML = `
      <span><strong>${s.word_count}</strong> words (~${s.estimated_pages} pg)</span>
      <span><strong>${s.bullet_count}</strong> bullets</span>
      <span><strong>${Math.round((s.quantified_ratio || 0) * 100)}%</strong> quantified</span>
      <span><strong>${s.estimated_read_time_sec}s</strong> scan time</span>
    `;

    // Subscores
    const subGrid = $("subscoresGrid");
    subGrid.innerHTML = Object.values(report.subscores)
      .map((sub) => {
        const col = scoreColor(sub.score);
        return `
          <div class="subscore-card">
            <div class="subscore-top">
              <span class="subscore-label">${escapeHtml(sub.label)}</span>
              <span class="subscore-val" style="color:${col}">${sub.score}</span>
            </div>
            <div class="bar-track">
              <div class="bar-fill" style="width:${sub.score}%;background:${col}"></div>
            </div>
            <div class="subscore-summary">${escapeHtml(sub.summary)}</div>
          </div>
        `;
      })
      .join("");

    renderOverviewTab(report);
    renderKeywordsTab(report);
    renderBulletsTab(report);
    renderAiTab(report);

    if (report.ai_insights) {
      activateTab("ai");
    }
  }

  function renderOverviewTab(report) {
    const recsHtml = report.recommendations
      .map((rec) => {
        const badgeClass =
          rec.priority === "high"
            ? "badge-danger"
            : rec.priority === "medium"
              ? "badge-warn"
              : "badge-info";
        return `
          <div class="rec-card">
            <div class="rec-head">
              <div>
                <span class="badge ${badgeClass}">${escapeHtml(rec.priority.toUpperCase())}</span>
                <span class="rec-title">${escapeHtml(rec.title)}</span>
              </div>
              <span class="badge badge-neutral">${escapeHtml(rec.category)} · ${escapeHtml(rec.potential_gain)}</span>
            </div>
            <p class="rec-detail">${escapeHtml(rec.detail)}</p>
          </div>
        `;
      })
      .join("");

    const c = report.contact;
    const sec = report.sections;
    const tone = report.tone_audit;

    $("tab-overview").innerHTML = `
      <div class="section-block">
        <h3>Prioritized Action Plan</h3>
        ${recsHtml}
      </div>
      <div class="audit-grid">
        <div class="audit-box">
          <h4>Contact &amp; Links (${c.completeness_score}%)</h4>
          <ul class="check-list">
            <li><span>Email</span><span>${c.email ? escapeHtml(c.email) : '<span class="badge badge-danger">Missing</span>'}</span></li>
            <li><span>Phone</span><span>${c.phone ? escapeHtml(c.phone) : '<span class="badge badge-warn">Missing</span>'}</span></li>
            <li><span>LinkedIn</span><span>${c.linkedin ? escapeHtml(c.linkedin) : '<span class="badge badge-warn">Missing</span>'}</span></li>
            <li><span>GitHub / Portfolio</span><span>${c.github || c.portfolio ? escapeHtml(c.github || c.portfolio) : '<span class="badge badge-neutral">Optional</span>'}</span></li>
          </ul>
        </div>

        <div class="audit-box">
          <h4>ATS Sections &amp; Tone</h4>
          <ul class="check-list">
            <li><span>Detected Sections</span><span>${sec.detected.length ? escapeHtml(sec.detected.join(", ")) : "None"}</span></li>
            <li><span>Missing Core</span><span>${sec.missing_recommended.length ? escapeHtml(sec.missing_recommended.join(", ")) : '<span class="badge badge-success">All present</span>'}</span></li>
            <li><span>Strong Verb Ratio</span><span>${Math.round((tone.strong_verb_ratio || 0) * 100)}%</span></li>
            <li><span>Clichés / Pronouns</span><span>${tone.cliches_found.length} clichés · ${tone.first_person_pronouns} pronouns</span></li>
          </ul>
        </div>
      </div>
    `;
  }

  function renderKeywordsTab(report) {
    const kw = report.keywords;
    let jdSection = "";

    if (kw.has_job_description) {
      const matchedChips = kw.matched_skills.length
        ? kw.matched_skills.map((m) => `<span class="chip chip-match">${escapeHtml(m.skill)}</span>`).join("")
        : '<span class="subtitle">No target skills matched yet.</span>';

      const missingChips = kw.missing_skills.length
        ? kw.missing_skills
            .map((m) => {
              const cls = m.priority === "high" ? "chip-miss-high" : "chip-miss-med";
              return `<span class="chip ${cls}">${escapeHtml(m.skill)} (${escapeHtml(m.priority)})</span>`;
            })
            .join("")
        : '<span class="chip chip-match">All extracted JD skills matched!</span>';

      const domainMissing = kw.missing_domain_terms.length
        ? kw.missing_domain_terms.map((t) => `<span class="chip">${escapeHtml(t)}</span>`).join("")
        : '<span class="subtitle">Strong domain vocabulary coverage.</span>';

      jdSection = `
        <div class="section-block">
          <h3>Job Description Match (${kw.match_percentage ?? 0}%)</h3>
          <div class="audit-grid">
            <div class="audit-box">
              <h4>Matched Target Skills (${kw.matched_skills.length})</h4>
              <div class="chips">${matchedChips}</div>
            </div>
            <div class="audit-box">
              <h4>Missing Target Skills (${kw.missing_skills.length})</h4>
              <div class="chips">${missingChips}</div>
            </div>
          </div>
        </div>
        <div class="section-block">
          <h3>Additional JD Domain Terms Not Found</h3>
          <div class="chips">${domainMissing}</div>
        </div>
      `;
    } else {
      jdSection = `
        <div class="rec-card">
          <div class="rec-title">No Job Description Provided</div>
          <p class="rec-detail">Paste a target job description on the left and re-run analysis to unlock exact keyword gap detection and match percentage.</p>
        </div>
      `;
    }

    const categories = Object.entries(kw.resume_skills || {});
    const detectedHtml = categories.length
      ? categories
          .map(
            ([cat, skills]) => `
            <div class="audit-box">
              <h4>${escapeHtml(cat)}</h4>
              <div class="chips">${skills.map((s) => `<span class="chip">${escapeHtml(s)}</span>`).join("")}</div>
            </div>`
          )
          .join("")
      : '<p class="subtitle">No standard taxonomy skills detected.</p>';

    $("tab-keywords").innerHTML = `
      ${jdSection}
      <div class="section-block">
        <h3>Skills Detected in Your Resume</h3>
        <div class="audit-grid">${detectedHtml}</div>
      </div>
    `;
  }

  function renderBulletsTab(report) {
    const bullets = report.bullet_analysis || [];
    const customBox = `
      <div class="custom-rewriter">
        <strong>Test &amp; Rewrite Any Bullet Point</strong>
        <div class="custom-rewriter-row">
          <input id="customBulletInput" type="text" placeholder="e.g. Responsible for building APIs and helping with deployments" />
          <button id="customRewriteBtn" class="btn btn-primary btn-sm" style="flex:0 0 auto" type="button">Rewrite</button>
        </div>
        <div id="customRewriteOutput" class="bullet-rewrite-box hidden" style="margin-top:10px"></div>
      </div>
    `;

    const listHtml = bullets.length
      ? bullets
          .map((b) => {
            const statusClass =
              b.status === "strong"
                ? "badge-success"
                : b.status === "ok"
                  ? "badge-warn"
                  : "badge-danger";
            const statusLabel =
              b.status === "strong" ? "Strong" : b.status === "ok" ? "Can Improve" : "Needs Work";
            const issuesHtml = b.issues.length
              ? `<ul class="bullet-issues">${b.issues.map((i) => `<li>${escapeHtml(i)}</li>`).join("")}</ul>`
              : "";
            const rewriteHtml =
              b.suggested_rewrite && b.suggested_rewrite !== b.original
                ? `
                  <div class="bullet-rewrite-box" id="rewrite-box-${b.index}">
                    <div class="bullet-rewrite-label">Suggested Rewrite</div>
                    <div class="rewrite-text">${escapeHtml(b.suggested_rewrite)}</div>
                  </div>
                `
                : `<div class="bullet-rewrite-box hidden" id="rewrite-box-${b.index}"><div class="bullet-rewrite-label">Suggested Rewrite</div><div class="rewrite-text"></div></div>`;

            return `
              <div class="bullet-card">
                <div class="rec-head">
                  <span class="badge ${statusClass}">Bullet #${b.index} · ${statusLabel} (${b.score}/100)</span>
                </div>
                <div class="bullet-original">${escapeHtml(b.original)}</div>
                ${issuesHtml}
                ${rewriteHtml}
                <div class="bullet-actions">
                  <button class="btn btn-sm btn-outline ai-rewrite-btn" data-index="${b.index}" type="button">Generate Fresh Rewrite</button>
                  <button class="btn btn-sm btn-ghost copy-rewrite-btn" data-index="${b.index}" type="button">Copy Suggestion</button>
                </div>
              </div>
            `;
          })
          .join("")
      : '<div class="rec-card"><p class="rec-detail">No bulleted items detected. Start experience achievements with "-" or "•" to get bullet-level scoring and rewrites.</p></div>';

    $("tab-bullets").innerHTML = customBox + listHtml;

    $("customRewriteBtn").addEventListener("click", async () => {
      const text = $("customBulletInput").value.trim();
      if (!text) return;
      const out = $("customRewriteOutput");
      out.classList.remove("hidden");
      out.innerHTML = '<div class="bullet-rewrite-label">Rewriting...</div>';
      try {
        const res = await requestBulletRewrite(text);
        const alts = (res.alternatives || [])
          .filter((a) => a && a !== res.improved)
          .map((a) => `<li style="margin-top:4px">${escapeHtml(a)}</li>`)
          .join("");
        out.innerHTML = `
          <div class="bullet-rewrite-label">Suggested Rewrite (${escapeHtml(res.mode || "local")})</div>
          <div>${escapeHtml(res.improved)}</div>
          ${alts ? `<ul style="margin:6px 0 0;padding-left:18px;font-size:0.8rem">${alts}</ul>` : ""}
          <div class="subtitle" style="margin-top:6px;font-size:0.76rem">${escapeHtml(res.rationale || "")}</div>
        `;
      } catch (err) {
        out.textContent = err.message;
      }
    });

    $("tab-bullets").querySelectorAll(".ai-rewrite-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const idx = Number(btn.dataset.index);
        const bulletObj = bullets.find((x) => x.index === idx);
        if (!bulletObj) return;
        btn.disabled = true;
        btn.textContent = "Rewriting...";
        try {
          const res = await requestBulletRewrite(bulletObj.original);
          bulletObj.suggested_rewrite = res.improved;
          const box = $(`rewrite-box-${idx}`);
          box.classList.remove("hidden");
          box.querySelector(".rewrite-text").textContent = res.improved;
          showToast("Bullet rewrite updated");
        } catch (err) {
          showToast(err.message);
        } finally {
          btn.disabled = false;
          btn.textContent = "Generate Fresh Rewrite";
        }
      });
    });

    $("tab-bullets").querySelectorAll(".copy-rewrite-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.index);
        const bulletObj = bullets.find((x) => x.index === idx);
        if (bulletObj) copyText(bulletObj.suggested_rewrite || bulletObj.original);
      });
    });
  }

  async function requestBulletRewrite(bullet) {
    const res = await fetch("/api/rewrite-bullet", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        bullet,
        target_role: $("targetRoleInput").value.trim(),
        job_description: $("jobDescription").value,
        ...getAiSettings(),
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Bullet rewrite failed.");
    return data;
  }

  function renderAiTab(report) {
    const ai = report.ai_insights;
    if (!ai) {
      $("tab-ai").innerHTML = `
        <div class="ai-card">
          <h3>Unlock Deep LLM Critique</h3>
          <p class="rec-detail" style="margin-bottom:10px">
            This report was generated offline by the deterministic ATS &amp; NLP engine. To add tailored executive critique, role-fit reasoning, a rewritten summary, and likely interview questions, open <strong>AI Settings</strong> in the top right and provide a Google Gemini or OpenAI API key.
          </p>
          <button id="openSettingsInlineBtn" class="btn btn-sm btn-outline" type="button">Open AI Settings</button>
        </div>
      `;
      $("openSettingsInlineBtn").addEventListener("click", () => {
        $("settingsDrawer").classList.remove("hidden");
        $("apiKeyInput").focus();
      });
      return;
    }

    const fit = ai.role_fit || {};
    const rewrites = (ai.bullet_rewrites || [])
      .map(
        (rw) => `
        <div class="bullet-card">
          <div class="bullet-original"><strong>Original:</strong> ${escapeHtml(rw.original)}</div>
          <div class="bullet-rewrite-box">
            <div class="bullet-rewrite-label">AI Rewrite</div>
            <div>${escapeHtml(rw.improved)}</div>
          </div>
          <p class="rec-detail" style="margin-top:6px">${escapeHtml(rw.why || "")}</p>
        </div>`
      )
      .join("");

    const questions = (ai.interview_questions || [])
      .map(
        (q) => `
        <div class="rec-card">
          <div class="rec-title">${escapeHtml(q.question)}</div>
          <p class="rec-detail">Focus: ${escapeHtml(q.focus || "")}</p>
        </div>`
      )
      .join("");

    $("tab-ai").innerHTML = `
      <div class="ai-card">
        <div class="rec-head">
          <h3 style="margin:0">Executive Critique</h3>
          <span class="badge badge-success">Fit: ${escapeHtml(fit.fit_level || "Reviewed")}</span>
        </div>
        <p class="rec-detail" style="color:var(--text);margin-bottom:8px">${escapeHtml(ai.executive_summary || "")}</p>
        <p class="rec-detail">${escapeHtml(fit.reasoning || "")}</p>
      </div>

      <div class="audit-grid" style="margin-bottom:16px">
        <div class="audit-box">
          <h4>Key Strengths</h4>
          <ul class="check-list">${(fit.strengths || []).map((s) => `<li><span>${escapeHtml(s)}</span></li>`).join("")}</ul>
        </div>
        <div class="audit-box">
          <h4>Gaps &amp; Risks</h4>
          <ul class="check-list">${(fit.gaps || []).map((g) => `<li><span>${escapeHtml(g)}</span></li>`).join("")}</ul>
        </div>
      </div>

      ${
        ai.tailored_summary
          ? `
        <div class="ai-card">
          <div class="rec-head">
            <h3 style="margin:0">Tailored Professional Summary</h3>
            <button id="copySummaryBtn" class="btn btn-sm btn-ghost" type="button">Copy</button>
          </div>
          <p class="rec-detail" style="color:var(--text)">${escapeHtml(ai.tailored_summary)}</p>
        </div>`
          : ""
      }

      ${rewrites ? `<div class="section-block"><h3>AI Bullet Rewrites</h3>${rewrites}</div>` : ""}
      ${questions ? `<div class="section-block"><h3>Likely Interview Questions</h3>${questions}</div>` : ""}
    `;

    if (ai.tailored_summary && $("copySummaryBtn")) {
      $("copySummaryBtn").addEventListener("click", () => copyText(ai.tailored_summary));
    }
  }

  function activateTab(tabName) {
    document.querySelectorAll(".tab").forEach((t) => {
      const active = t.dataset.tab === tabName;
      t.classList.toggle("active", active);
      t.setAttribute("aria-selected", String(active));
    });
    document.querySelectorAll(".tab-panel").forEach((p) => {
      p.classList.toggle("active", p.id === `tab-${tabName}`);
    });
  }

  async function exportReport(format) {
    if (!state.report) return;
    try {
      const res = await fetch("/api/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ report: state.report, format }),
      });
      if (!res.ok) throw new Error("Export failed.");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = format === "json" ? "resume-analysis.json" : "resume-analysis.md";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      showToast(err.message);
    }
  }

  // Event bindings
  $("toggleSettingsBtn").addEventListener("click", () => {
    $("settingsDrawer").classList.toggle("hidden");
  });

  ["aiProviderSelect", "apiKeyInput", "modelInput", "baseUrlInput"].forEach((id) => {
    $(id).addEventListener("change", saveAiSettings);
    $(id).addEventListener("input", saveAiSettings);
  });

  $("resumeText").addEventListener("input", updateCounters);
  $("jobDescription").addEventListener("input", updateCounters);

  const dropZone = $("dropZone");
  const fileInput = $("fileInput");
  dropZone.addEventListener("click", () => fileInput.click());
  dropZone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });
  fileInput.addEventListener("change", () => {
    if (fileInput.files && fileInput.files[0]) {
      handleFileUpload(fileInput.files[0]);
      fileInput.value = "";
    }
  });
  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
  });
  dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  });

  $("analyzeBtn").addEventListener("click", runAnalysis);
  $("clearBtn").addEventListener("click", () => {
    $("resumeText").value = "";
    $("jobDescription").value = "";
    $("targetRoleInput").value = "";
    $("uploadStatus").classList.add("hidden");
    showError("");
    updateCounters();
  });

  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => activateTab(tab.dataset.tab));
  });

  $("exportMdBtn").addEventListener("click", () => exportReport("markdown"));
  $("exportJsonBtn").addEventListener("click", () => exportReport("json"));
  $("printBtn").addEventListener("click", () => window.print());

  init();
})();
