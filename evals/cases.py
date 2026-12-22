"""Made-up CV and job pairs, each with the verdict a careful recruiter would give.

The expected verdicts were written by reading each pair as a person would,
before the service was run on them. No real person or company is described.

A verdict of None means the service should refuse to score: the job names
nothing it can check.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    id: str
    cv: str
    job: str
    expected: str | None
    why: str


def cv(name: str, roles: list[tuple[str, str, str]], skills: str, extra: str = "") -> str:
    """Write a plain made-up CV: name, email, dated roles, a skills line."""
    handle = name.lower().replace(" ", ".")
    lines = [name, f"{handle}@example.com | +91 90000 00000", "", "Work Experience"]
    for title, dates, did in roles:
        lines += [title, dates, f"- {did}", ""]
    lines += ["Skills", skills]
    if extra:
        lines += ["", extra]
    return "\n".join(lines) + "\n"


BACKEND_JOB = """\
Backend Engineer, Example Payments

Requirements
- 4+ years building backend services
- Python, FastAPI, PostgreSQL, Docker, REST APIs

Nice to have
- Kubernetes, AWS
"""

DATA_SCIENCE_JOB = """\
Data Scientist, Sample Health Labs

What you'll need
- 3+ years in data science
- Python, pandas, NumPy, Machine Learning, SQL

Good to have: PyTorch, TensorFlow
"""

FRONTEND_HEAVY_FULL_STACK_JOB = """\
Full-Stack Engineer, Demo Travel Co

Must Have Skills:
- React, TypeScript, Node.js, PostgreSQL, Docker, AWS
Exp: 5-8 Yrs
"""

DEVOPS_JOB = """\
DevOps Engineer, Placeholder Cloud Pvt Ltd

Requirements
- 5 years of experience running production systems
- AWS, Terraform, Kubernetes, Docker, Linux, CI/CD
"""

AZURE_DEVOPS_JOB = """\
Platform Engineer, Fictional Bank

Requirements
- 4+ years
- Azure, Terraform, Kubernetes, .NET, Linux
"""

PM_JOB = """\
Product Manager, Imaginary Retail Tech

About you
- 6+ years in product roles
- Product Management, Agile, Stakeholder Management, SQL

Bonus points: Figma
"""

BI_JOB = """\
BI Analyst, Pretend FMCG Ltd

Requirements
- 2+ years in reporting
- Excel, Power BI, SQL
- Python is a plus
"""

SALES_JOB = """\
Enterprise Sales Lead, Example SaaS

Requirements
- 8+ years in B2B sales
- Go to market planning for new regions
- Stakeholder Management
"""

ERP_JOB = """\
SAP Consultant, Example Advisory

Requirements
- SAP S/4HANA, SAP FICO
- Client workshops
"""

JAVA_JOB = """\
Java Developer, Sample Insurance

Requirements
- 3+ years
- Java, Spring Boot, MySQL, REST APIs
"""

# --- CVs -------------------------------------------------------------------

PRIYA = cv(
    "Priya Nair",
    [
        ("Senior Backend Engineer, Example Logistics", "Jan 2020 - Present", "Built APIs."),
        ("Backend Engineer, Sample Retail", "Jul 2017 - Dec 2019", "Wrote services."),
    ],
    "Python, FastAPI, PostgreSQL, Docker, REST APIs, Kubernetes, AWS",
)

PRIYA_ALIASES = cv(
    "Priya Nair",
    [("Backend Engineer, Example Logistics", "2019 - Present", "Built APIs.")],
    "Python, FastAPI, Postgres, Docker, RESTful APIs, K8s",
)

RAHUL_JUNIOR = cv(
    "Rahul Verma",
    [("Junior Developer, Demo Studio", "Jun 2025 - Present", "Fixed bugs in APIs.")],
    "Python, FastAPI, PostgreSQL, Docker, REST APIs",
)

KAVYA_MARKETING = cv(
    "Kavya Iyer",
    [("Marketing Manager, Sample Foods", "Apr 2016 - Present", "Ran campaigns.")],
    "Campaign planning, Brand strategy, Copywriting, Excel",
)

ANIL_HALF = cv(
    "Anil Shah",
    [("Software Engineer, Example Media", "Mar 2018 - Present", "Built internal tools.")],
    "Python, Docker, Git",
)

MEERA_JAVA = cv(
    "Meera Joshi",
    [("Java Developer, Sample Bank", "Aug 2017 - Present", "Built payment services.")],
    "Java, Spring Boot, MySQL, REST APIs, Docker",
)

HOBBY_RUST = cv(
    "Dev Malhotra",
    [("Support Engineer, Demo Telecom", "Jan 2019 - Present", "Handled customer tickets.")],
    "Customer support, Ticketing, Linux",
    extra="Interests\nLearning Python, Docker and PostgreSQL in my free time",
)

NEGATED_K8S = cv(
    "Sana Qureshi",
    [("DevOps Engineer, Example Cloud", "Feb 2019 - Present", "Ran AWS with Terraform.")],
    "AWS, Terraform, Docker, Linux, CI/CD",
    extra="Notes\nNo hands-on experience with Kubernetes yet.",
)

ROHAN_DEVOPS = cv(
    "Rohan Das",
    [("Site Reliability Engineer, Sample Games", "May 2018 - Present", "Ran Kubernetes.")],
    "AWS, Terraform, Kubernetes, Docker, Linux, CI/CD, GitHub Actions",
)

NEHA_DS = cv(
    "Neha Kulkarni",
    [("Data Scientist, Example Insurance", "Sep 2020 - Present", "Built churn models.")],
    "Python, pandas, NumPy, Machine Learning, SQL, PyTorch",
)

IMRAN_ANALYST = cv(
    "Imran Khan",
    [("Data Analyst, Sample Retail", "Jan 2021 - Present", "Built dashboards.")],
    "SQL, Excel, Power BI, Python",
)

TARA_FRONTEND = cv(
    "Tara Menon",
    [("Frontend Engineer, Demo Travel", "Mar 2018 - Present", "Built booking pages.")],
    "React, TypeScript, HTML, CSS, Figma",
)

VIKRAM_PM = cv(
    "Vikram Rao",
    [
        ("Senior Product Manager, Sample Retail", "2019 - Present", "Led the app roadmap."),
        ("Product Manager, Example Commerce", "2015 - 2019", "Ran discovery."),
    ],
    "Product Management, Agile, Stakeholder Management, SQL, Figma",
)

LATA_EXCEL_WORD = cv(
    "Lata Pillai",
    [("Operations Executive, Sample FMCG", "Jan 2022 - Present", "Ran weekly reviews.")],
    "Planning, Vendor follow-up",
    extra="Summary\nI excel at keeping reports on time.",
)

GOPAL_GO_DEV = cv(
    "Gopal Reddy",
    [("Backend Engineer, Example Fintech", "2016 - Present", "Built services in Go.")],
    "Go, PostgreSQL, Docker, Kubernetes",
)

ARJUN_NEAR_MISS = cv(
    "Arjun Bose",
    [("Backend Engineer, Example Payments Ltd", "Jun 2023 - Present", "Built APIs.")],
    "Python, FastAPI, PostgreSQL, Docker, REST APIs, AWS",
)

FATIMA_EDU_ONLY = cv(
    "Fatima Sheikh",
    [("Backend Engineer, Sample Labs", "", "Built APIs in Python.")],
    "Python, FastAPI, PostgreSQL, Docker, REST APIs",
)

CASES: tuple[Case, ...] = (
    Case("perfect-backend", PRIYA, BACKEND_JOB, "strong", "Every skill and plenty of years."),
    Case(
        "aliases",
        PRIYA_ALIASES,
        BACKEND_JOB,
        "strong",
        "Same skills written as Postgres, RESTful APIs and K8s.",
    ),
    Case("too-junior", RAHUL_JUNIOR, BACKEND_JOB, "partial", "Right skills, about 1.5 years."),
    Case("wrong-field", KAVYA_MARKETING, BACKEND_JOB, "weak", "Marketing CV for a backend job."),
    Case("half-skills", ANIL_HALF, BACKEND_JOB, "partial", "Python and Docker only."),
    Case("other-language", MEERA_JAVA, BACKEND_JOB, "weak", "A Java CV for a Python job."),
    Case("java-fit", MEERA_JAVA, JAVA_JOB, "strong", "Every Java skill and enough years."),
    Case(
        "hobby-skills",
        HOBBY_RUST,
        BACKEND_JOB,
        "weak",
        "The skills appear only as things being learnt in free time.",
    ),
    Case(
        "negated-skill",
        NEGATED_K8S,
        DEVOPS_JOB,
        "partial",
        "Says plainly it has no Kubernetes; the rest fits.",
    ),
    Case("devops-fit", ROHAN_DEVOPS, DEVOPS_JOB, "strong", "Every skill, 7+ years."),
    Case(
        "devops-vs-azure", ROHAN_DEVOPS, AZURE_DEVOPS_JOB, "partial", "Has 3 of 5; no Azure, .NET."
    ),
    Case("ds-fit", NEHA_DS, DATA_SCIENCE_JOB, "strong", "Every skill and enough years."),
    Case("analyst-vs-ds", IMRAN_ANALYST, DATA_SCIENCE_JOB, "partial", "SQL and Python, no ML."),
    Case("analyst-vs-bi", IMRAN_ANALYST, BI_JOB, "strong", "Excel, Power BI and SQL, plus Python."),
    Case(
        "frontend-vs-full-stack",
        TARA_FRONTEND,
        FRONTEND_HEAVY_FULL_STACK_JOB,
        "partial",
        "React and TypeScript, but no back end or cloud.",
    ),
    Case("pm-fit", VIKRAM_PM, PM_JOB, "strong", "Every skill and about 11 years."),
    Case("pm-vs-backend", VIKRAM_PM, BACKEND_JOB, "weak", "A product CV for an engineering job."),
    Case(
        "excel-the-verb",
        LATA_EXCEL_WORD,
        BI_JOB,
        "weak",
        "'I excel at' is not the Excel skill; nothing else fits.",
    ),
    Case(
        "go-to-market",
        GOPAL_GO_DEV,
        SALES_JOB,
        "weak",
        "A Go developer for a sales job that says 'go to market'.",
    ),
    Case(
        "unknown-skills", PRIYA, ERP_JOB, None, "The job names only SAP skills the service lacks."
    ),
    Case(
        "near-miss-years",
        ARJUN_NEAR_MISS,
        BACKEND_JOB,
        "partial",
        "Every skill but about 3.5 years against 4+. A recruiter would still call it close.",
    ),
    Case(
        "undated-roles",
        FATIMA_EDU_ONLY,
        BACKEND_JOB,
        "partial",
        "Every skill, but no dates, so the years cannot be checked.",
    ),
)
