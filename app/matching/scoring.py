"""Small, deterministic role and technology scoring rules."""

import re
from app.matching import rules as r

NEXT_JS = "Next.js"


def has(patterns, text):
    return any(re.search(pattern, text, re.I) for pattern in patterns)


def role_tier(title):
    developer = has([r"backend|back[- ]end|full[- ]?stack|software\s+(?:engineer|developer)"], title)
    if not developer and has(r.SUPPORT_TARGET_ROLE, title):
        return "support"
    if not developer and has(r.QA_TARGET_ROLE, title):
        return "qa"
    if has([r"frontend|front[- ]end|\bui\b"], title) and not developer:
        return "frontend"
    if has(
        [
            r"\b(?:backend|back[- ]end|api)\b|\b(?:node(?:\.js|js)?|express|nestjs|python|django|fastapi|typescript)\s+(?:engineer|developer)\b"
        ],
        title,
    ):
        return "backend"
    return "fullstack" if has([r"full[- ]?stack"], title) else "software"


def _base(tier, skills):
    bases = {
        "support": 34,
        "qa": 38,
        "frontend": 40 if "Angular" in skills else 36,
        "backend": 46,
        "fullstack": 45 if "Angular" in skills else 42,
        "software": 44,
    }
    return bases[tier]


def _stack(skills):
    node = 16 if "Node.js / Express" in skills else 12 if "TypeScript / JavaScript" in skills else 0
    python = 15 if {"Django", "FastAPI"} & skills else 12 if "Python" in skills else 0
    frontend = 10 if "Angular" in skills else 5 if {"React", NEXT_JS} & skills else 0
    bonuses = {
        "SQL / Databases": 6,
        "Docker / Containers & Linux": 4,
        "QA / Testing": 4,
        "AI / LLM applications": 10,
        "Workflow automation / integrations": 10,
        "Application & IT Support": 8,
    }
    return min(26, node + python + frontend + sum(points for name, points in bonuses.items() if name in skills))


def _ceiling(tier, skills):
    if tier == "fullstack":
        return 95 if "Angular" in skills else 85 if {"React", NEXT_JS} & skills else 100
    if tier == "frontend" and {"React", NEXT_JS} & skills and "Angular" not in skills:
        return 82
    return {"support": 78, "qa": 85}.get(tier, 100)


def score(title, skills, tools, *, title_entry, body_entry, experience, local):
    skills = set(skills)
    tier = role_tier(title)
    seniority = 16 if title_entry else 12 if body_entry else 10 if not experience.mentions else 0
    value = _base(tier, skills) + _stack(skills) + seniority + (12 if local else 10) + 4
    return max(0, min(value + (4 if tools else 0), _ceiling(tier, skills), 100))
