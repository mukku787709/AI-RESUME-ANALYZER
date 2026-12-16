"""Curated skill taxonomy, action verbs, clichés, and section aliases for resume analysis."""

from __future__ import annotations

SKILL_CATEGORIES: dict[str, list[str]] = {
    "Languages": [
        "python", "javascript", "typescript", "java", "go", "golang", "rust",
        "c++", "c#", "ruby", "php", "swift", "kotlin", "scala", "r", "sql",
        "bash", "shell", "html", "css",
    ],
    "Frontend & Mobile": [
        "react", "next.js", "nextjs", "vue", "angular", "svelte", "tailwind",
        "redux", "graphql", "webpack", "vite", "react native", "flutter",
        "ios", "android", "accessibility", "wcag", "responsive design",
    ],
    "Backend & APIs": [
        "node.js", "nodejs", "express", "fastapi", "django", "flask", "spring boot",
        "ruby on rails", "asp.net", "grpc", "rest", "restful", "microservices",
        "websockets", "celery", "kafka", "rabbitmq", "redis",
    ],
    "Data & AI/ML": [
        "machine learning", "deep learning", "nlp", "natural language processing",
        "llm", "llms", "generative ai", "rag", "langchain", "llamaindex",
        "pytorch", "tensorflow", "scikit-learn", "pandas", "numpy", "spark",
        "pyspark", "airflow", "dbt", "snowflake", "bigquery", "databricks",
        "fine-tuning", "embeddings", "vector database", "mlops", "a/b testing",
        "experimentation", "statistics", "computer vision", "transformers",
    ],
    "Cloud & DevOps": [
        "aws", "gcp", "google cloud", "azure", "docker", "kubernetes", "k8s",
        "terraform", "ansible", "ci/cd", "github actions", "jenkins", "gitlab ci",
        "linux", "nginx", "prometheus", "grafana", "datadog", "opentelemetry",
        "serverless", "lambda", "cloudformation", "helm",
    ],
    "Databases": [
        "postgresql", "postgres", "mysql", "mongodb", "dynamodb", "sqlite",
        "elasticsearch", "opensearch", "cassandra", "pinecone", "pgvector",
        "supabase", "firebase", "oracle",
    ],
    "Security & Quality": [
        "oauth", "oauth2", "jwt", "sso", "rbac", "soc2", "owasp", "tls",
        "pytest", "jest", "cypress", "playwright", "selenium", "unit testing",
        "integration testing", "tdd", "load testing",
    ],
    "Product & Leadership": [
        "product strategy", "roadmap", "stakeholder management", "agile", "scrum",
        "kanban", "jira", "okr", "okrs", "kpi", "kpis", "user research",
        "product analytics", "cross-functional", "mentoring", "technical leadership",
        "architecture", "system design", "code review", "go-to-market", "b2b", "saas",
    ],
}

SKILL_ALIASES: dict[str, str] = {
    "js": "javascript",
    "ts": "typescript",
    "k8s": "kubernetes",
    "postgres": "postgresql",
    "golang": "go",
    "nextjs": "next.js",
    "nodejs": "node.js",
    "restful": "rest",
    "llms": "llm",
    "google cloud": "gcp",
    "okrs": "okr",
    "kpis": "kpi",
    "a/b": "a/b testing",
}

ALL_KNOWN_SKILLS: dict[str, str] = {}
for _cat, _skills in SKILL_CATEGORIES.items():
    for _skill in _skills:
        ALL_KNOWN_SKILLS[_skill] = _cat

STRONG_ACTION_VERBS: set[str] = {
    "accelerated", "architected", "automated", "built", "championed", "consolidated",
    "converted", "created", "cut", "decreased", "delivered", "deployed", "designed",
    "developed", "devised", "directed", "doubled", "drove", "eliminated", "enabled",
    "engineered", "established", "expanded", "expedited", "founded", "generated",
    "grew", "hardened", "headed", "implemented", "improved", "increased", "initiated",
    "innovated", "integrated", "introduced", "launched", "led", "lowered", "maximized",
    "mentored", "migrated", "minimized", "modernized", "negotiated", "optimized",
    "orchestrated", "outperformed", "overhauled", "owned", "partnered", "pioneered",
    "produced", "quantified", "re-architected", "rebuilt", "reduced", "refactored",
    "remediated", "redesigned", "resolved", "revamped", "scaled", "secured",
    "shipped", "simplified", "solved", "spearheaded", "standardized", "streamlined",
    "strengthened", "structured", "surpassed", "transformed", "trimmed", "tripled",
    "unified", "upgraded", "validated",
}

WEAK_PHRASES: list[tuple[str, str]] = [
    ("responsible for", "Replace passive 'Responsible for' with a direct action verb like 'Led', 'Built', or 'Owned'."),
    ("duties included", "Replace 'Duties included' with concrete accomplishments and measurable outcomes."),
    ("worked on", "Specify what you built, shipped, or improved instead of 'Worked on'."),
    ("helped with", "Clarify your exact contribution instead of 'Helped with' (e.g., 'Co-engineered', 'Contributed to')."),
    ("assisted with", "Replace 'Assisted with' with an ownership-oriented verb showing your specific impact."),
    ("tasked with", "Replace 'Tasked with' with what you actually delivered and the result."),
    ("various", "Replace vague 'various' with exact counts, technologies, or scope."),
    ("etc.", "Avoid 'etc.' — list the highest-value concrete items relevant to the target role."),
]

CLICHE_BUZZWORDS: set[str] = {
    "hardworking", "team player", "self-starter", "go-getter", "synergy",
    "think outside the box", "detail-oriented", "results-driven", "passionate",
    "guru", "ninja", "rockstar", "wizard", "dynamic", "proactive",
    "fast learner", "people person", "proven track record", "thought leader",
}

SECTION_ALIASES: dict[str, list[str]] = {
    "summary": ["summary", "professional summary", "profile", "about", "about me", "objective", "career objective", "executive summary"],
    "experience": ["experience", "work experience", "professional experience", "employment", "employment history", "career history"],
    "projects": ["projects", "selected projects", "key projects", "personal projects", "open source"],
    "skills": ["skills", "technical skills", "core competencies", "technologies", "tech stack", "tools & technologies"],
    "education": ["education", "academic background", "academics", "degrees"],
    "certifications": ["certifications", "licenses & certifications", "certificates", "credentials"],
    "awards": ["awards", "honors", "achievements", "publications", "patents"],
}

JD_STOPWORDS: set[str] = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "as", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "should", "could",
    "can", "may", "might", "must", "we", "you", "our", "your", "their", "they",
    "this", "that", "these", "those", "it", "its", "who", "what", "which", "when",
    "where", "how", "why", "all", "any", "both", "each", "more", "most", "other",
    "some", "such", "no", "not", "only", "own", "same", "so", "than", "too",
    "very", "just", "about", "above", "after", "again", "against", "between",
    "into", "through", "during", "before", "under", "over", "up", "down", "out",
    "off", "then", "once", "here", "there", "role", "team", "work", "working",
    "experience", "years", "year", "strong", "ability", "skills", "skill",
    "requirements", "required", "preferred", "plus", "including", "using",
    "build", "building", "looking", "join", "company", "candidate", "position",
    "responsibilities", "qualifications", "equal", "opportunity", "employer",
    "benefits", "salary", "remote", "hybrid", "full", "time", "across", "within",
    "well", "new", "high", "good", "great", "best", "ensure", "support",
}
