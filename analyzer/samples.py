"""Built-in sample resumes and job descriptions for instant testing."""

SAMPLES: list[dict[str, str]] = [
    {
        "id": "fullstack-senior",
        "title": "Senior Full-Stack Engineer",
        "target_role": "Senior Full-Stack Software Engineer",
        "resume_text": """ALEX RIVERA
San Francisco, CA | alex.rivera@example.com | (415) 555-0192 | linkedin.com/in/alexrivera | github.com/alexrivera

PROFESSIONAL SUMMARY
Full-Stack Software Engineer with 6+ years of experience building high-throughput web applications and distributed APIs using TypeScript, React, Node.js, Python, and AWS.

WORK EXPERIENCE

Senior Software Engineer — Nimbus Cloud Corp (2022 – Present)
- Architected a multi-tenant analytics dashboard in React, TypeScript, and Next.js serving 45,000+ daily active users, reducing p95 page load latency by 42%.
- Led migration of 14 legacy REST endpoints to FastAPI and PostgreSQL microservices on AWS ECS, cutting infrastructure costs by $18,000/month.
- Built an automated CI/CD pipeline with GitHub Actions, Docker, and Playwright end-to-end tests, decreasing production rollbacks by 65%.
- Mentored 4 junior engineers through weekly architecture reviews and standardized TypeScript linting across 8 repositories.

Software Engineer — PulsePay Fintech (2019 – 2022)
- Responsible for developing payment reconciliation services in Node.js and Redis.
- Worked on the merchant onboarding portal in React and Redux, helping improve completion rates.
- Integrated Stripe webhooks and idempotent retry queues, processing $12M+ in monthly transaction volume with 99.98% reliability.
- Collaborated with product and design teams to ship 20+ customer-facing features in agile sprints.

SKILLS
Languages: TypeScript, JavaScript, Python, SQL, HTML, CSS
Frontend: React, Next.js, Redux, Tailwind, Playwright
Backend & Data: Node.js, FastAPI, PostgreSQL, Redis, GraphQL, REST
Cloud & DevOps: AWS, Docker, GitHub Actions, CI/CD, Terraform

EDUCATION
B.S. in Computer Science — University of California, Davis (2019)""",
        "job_description": """Senior Full-Stack Software Engineer
We are looking for a Senior Full-Stack Engineer to architect customer-facing web applications and scalable backend APIs.

Requirements:
- 5+ years of experience with TypeScript, React, Next.js, and Node.js or Python (FastAPI/Django)
- Strong experience with PostgreSQL, Redis, and REST or GraphQL APIs
- Production experience with AWS, Docker, Kubernetes, and CI/CD (GitHub Actions)
- Experience with observability tools such as Datadog or OpenTelemetry
- Track record of mentoring engineers, leading system design, and driving measurable performance improvements
- Familiarity with OAuth2 / RBAC security best practices""",
    },
    {
        "id": "ml-engineer",
        "title": "AI / ML Engineer",
        "target_role": "Applied AI / Machine Learning Engineer",
        "resume_text": """PRIYA NAIR
Seattle, WA | priya.nair@example.com | github.com/priyanair-ml | linkedin.com/in/priyanair

SUMMARY
Applied Machine Learning Engineer focused on production LLM pipelines, retrieval-augmented generation (RAG), and scalable NLP systems.

EXPERIENCE

Machine Learning Engineer — VectorScale AI (2023 – Present)
- Designed and deployed a hybrid RAG search pipeline using Python, PyTorch, pgvector, and FastAPI, improving answer faithfulness by 28% on a 1,200-query evaluation benchmark.
- Fine-tuned open-weights transformer models using LoRA and quantized inference, reducing GPU serving costs by 48% while maintaining sub-300ms p95 latency.
- Built automated offline/online evaluation harnesses and A/B testing dashboards for prompt and embedding iterations.

Data Scientist — Beacon Retail Analytics (2021 – 2023)
- Developed demand forecasting models in Python, scikit-learn, and XGBoost across 350+ retail SKUs, reducing stockouts by 19%.
- Worked on ETL pipelines in Airflow and Snowflake for daily feature generation.
- Partnered with merchandising stakeholders to translate model predictions into automated replenishment workflows.

PROJECTS
OpenEval Harness — Open-source Python library for evaluating RAG precision/recall with 850+ GitHub stars.

SKILLS
Python, PyTorch, Transformers, LLM, RAG, Embeddings, Vector Database, pgvector, FastAPI, Docker, Kubernetes, AWS, scikit-learn, Pandas, SQL, Snowflake, Airflow, A/B Testing

EDUCATION
M.S. in Computer Science (Machine Learning) — University of Washington""",
        "job_description": """Applied AI / ML Engineer
Join our AI Platform team to build production LLM applications, RAG architectures, and evaluation systems.

Qualifications:
- Proficiency in Python, PyTorch, Transformers, and LLM fine-tuning or RAG workflows
- Experience with vector databases (pgvector, Pinecone), embeddings, and retrieval optimization
- Ability to deploy low-latency ML services using FastAPI, Docker, Kubernetes, and AWS or GCP
- Experience designing LLM evaluation frameworks, experimentation, and A/B testing
- Familiarity with MLOps monitoring (OpenTelemetry, Datadog, or Prometheus)""",
    },
    {
        "id": "product-manager",
        "title": "Product Manager (Needs Polish)",
        "target_role": "Senior Product Manager, B2B SaaS",
        "resume_text": """jordan.lee@example.com
Jordan Lee

Objective
Hardworking and results-driven team player looking for a challenging Product Manager role where I can leverage my synergy and passion for technology.

Work History
Product Manager, Acme Software (2021 - Present)
- Responsible for managing the product roadmap for our B2B analytics tool.
- Helped with customer interviews and wrote PRDs for engineering teams.
- Worked on various dashboard features and collaborated with cross-functional teams.
- Attended daily standups and sprint planning meetings in Jira.

Associate Product Manager, BrightApps (2019 - 2021)
- Assisted with user onboarding flows and product analytics.
- Duties included tracking bugs, prioritizing backlog items, and supporting go-to-market launches.

Skills
Product Strategy, Jira, Agile, Scrum, Communication, Microsoft Office

Education
B.A. in Economics, State University, 2019""",
        "job_description": """Senior Product Manager — B2B SaaS Platform
We are seeking a data-driven Senior Product Manager to own our core enterprise analytics and self-serve onboarding experience.

What You'll Do:
- Own product strategy, roadmap prioritization, and OKR/KPI outcomes for our B2B SaaS platform
- Conduct structured user research, analyze product analytics funnels, and run A/B testing experiments
- Partner cross-functionally with Engineering, Design, and Go-To-Market teams to launch high-impact features
- Define enterprise requirements including SSO, RBAC, and stakeholder reporting
- Track adoption, retention, and ARR growth metrics using SQL and modern analytics tools""",
    },
]
