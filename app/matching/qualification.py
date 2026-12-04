"""Identify web role families and supported primary technology evidence."""

import re
from app.matching.scoring import has

FULLSTACK = [r"\bfull[- ]?stack\b"]
BACKEND = [r"\bbackend\b", r"\bback[- ]end\b", r"\bapi\s+(?:engineer|developer)\b"]
FRONTEND = [r"\bfrontend\b", r"\bfront[- ]end\b", r"\bui\s+developer\b"]
GENERIC = [r"\bsoftware\s+(?:engineer|developer)\b", r"\bweb\s+(?:engineer|developer)\b"]
WEB_DUTIES = [
    r"\bweb(?:site|sites| applications?| services?| apis?)\b",
    r"\b(?:api|backend|frontend) development\b",
]


def primary_evidence(text: str) -> list[str]:
    body = text.casefold()
    found = []
    if has([r"\bnode(?:\.js|js)\b", r"\bexpress(?:\.js)?\b"], body):
        found.append("Node.js / Express")
    if has([r"\bpython\b", r"\bdjango\b", r"\bfastapi\b"], body):
        found.append("Python / Django / FastAPI")
    return _frontend_evidence(body, found)


def _frontend_evidence(body, found):
    if has([r"\bangular\b"], body):
        found.append("Angular")
    if has([r"\breact(?:\.js|js)?\b(?!\s+native\b)"], body):
        found.append("React")
    web_language = has([r"\btypescript\b", r"\bjavascript\b"], body)
    if web_language and has([r"\bhtml5?\b"], body) and has([r"\bcss3?\b"], body):
        found.append("JavaScript/TypeScript + HTML/CSS")
    return found


def framework_gaps(text: str) -> list[str]:
    body = text.casefold()
    gaps = []
    if _framework_required(body, r"\bnest(?:\.js|js)\b") and not has([r"\bexpress(?:\.js)?\b"], body):
        gaps.append("NestJS framework gap")
    if _framework_required(body, r"\bnext(?:\.js|js)\b") and not has([r"\breact(?:\.js|js)?\b"], body):
        gaps.append("Next.js framework gap")
    return gaps


def _framework_required(body, pattern):
    return any(
        re.search(pattern, segment, re.I) and has(MANDATORY, segment) and not has(SOFT, segment)
        for segment in re.split(r"[.!?;\n]|\bbut\b", body)
    )


def stack_qualifies(family: str, evidence: list[str], gaps: list[str]) -> bool:
    backend = any(item.startswith(("Node.js", "Python")) for item in evidence)
    frontend = any(item in {"Angular", "React", "JavaScript/TypeScript + HTML/CSS"} for item in evidence)
    if family == "backend":
        return backend or "NestJS framework gap" in gaps
    if family == "frontend":
        return frontend or "Next.js framework gap" in gaps
    return (backend and frontend) or (backend and "Next.js framework gap" in gaps) or (
        frontend and "NestJS framework gap" in gaps
    )


def _title_family(title):
    if has(FULLSTACK, title):
        return "fullstack"
    if has(BACKEND, title) or has([r"\b(?:node(?:\.js)?|python|django|fastapi)\s+(?:engineer|developer)\b"], title):
        return "backend"
    if has(FRONTEND, title) or has([r"\b(?:angular|react)\s+(?:engineer|developer)\b"], title):
        return "frontend"
    return ""


def role_family(title: str, body: str) -> str:
    selected = _title_family(title.casefold())
    if selected:
        return selected
    if not has(GENERIC, title.casefold()) or not has(WEB_DUTIES, body.casefold()):
        return ""
    return _inferred_family(body)


def _inferred_family(body):
    found = primary_evidence(body)
    gaps = framework_gaps(body)
    backend = any(item.startswith(("Node.js", "Python")) for item in found) or "NestJS framework gap" in gaps
    frontend = any(item in {"Angular", "React", "JavaScript/TypeScript + HTML/CSS"} for item in found)
    frontend = frontend or "Next.js framework gap" in gaps
    if backend and frontend:
        return "fullstack"
    return "backend" if backend else "frontend" if frontend else "software"


UNSUPPORTED_STACKS = {
    "Java / Spring Boot": [r"\bjava\b", r"\bspring(?:\s*boot)?\b"],
    "PHP / Laravel": [r"\bphp\b", r"\blaravel\b"],
    "Go": [r"\bgolang\b", r"\bgo\s+(?:language|backend|development)\b"],
    ".NET / C#": [r"(?:^|[\s(])\.net\b", r"\bc#(?:\s|$|\))"],
    "Ruby / Rails": [r"\bruby\b", r"\bon\s+rails\b"],
    "Rust / Scala / Kotlin": [r"\b(?:rust|scala|kotlin)\b"],
}
MANDATORY = [r"\b(?:must|required|mandatory|essential|need to have|proficient in)\b"]
SOFT = [r"\b(?:optional|preferred|nice to have|bonus|not required|not mandatory)\b"]


def unsupported_required(text: str) -> str:
    for segment in re.split(r"[.!?;,\n]|\bbut\b", text):
        problem = _required_stack(segment)
        if problem:
            return problem
    return ""


def _required_stack(segment):
    for label, patterns in UNSUPPORTED_STACKS.items():
        for pattern in patterns:
            match = re.search(pattern, segment, re.I)
            if match and _mandatory_term(segment, match) and not _supported_alternative(segment, match):
                return f"Mandatory unsupported primary stack: {label}"
    return ""


def _mandatory_term(segment, match):
    window = segment[max(0, match.start() - 70) : match.end() + 55]
    return has(MANDATORY, window) and not has(SOFT, window)


def _supported_alternative(segment, match):
    unsupported = r"(?:java|spring|php|laravel|golang|\.net|c#|ruby|rails)"
    supported = r"(?:node|python|django|fastapi|express|angular|react)"
    before = segment[:match.start()]
    after = segment[match.end() :]
    left = re.search(rf"\b(?:{supported})\b.{{0,30}}\bor\s*$", before, re.I)
    right = re.match(rf"\s*or\b.{{0,30}}\b(?:{supported})\b", after, re.I)
    return bool(left or right)
