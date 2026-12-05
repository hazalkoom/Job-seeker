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
HTML_CSS_STACK = "JavaScript/TypeScript + HTML/CSS"
NESTJS_FRAMEWORK_GAP = "NestJS framework gap"
NEXTJS_FRAMEWORK_GAP = "Next.js framework gap"
REQUIREMENT_CLAUSE_BREAK = r"[!?;,\n]|\.(?=\s|$)|\bbut\b"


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
        found.append(HTML_CSS_STACK)
    return found


def framework_gaps(text: str) -> list[str]:
    body = text.casefold()
    gaps = []
    if _framework_required(body, r"\bnest(?:\.js|js)\b") and not has([r"\bexpress(?:\.js)?\b"], body):
        gaps.append(NESTJS_FRAMEWORK_GAP)
    if _framework_required(body, r"\bnext(?:\.js|js)\b") and not has([r"\breact(?:\.js|js)?\b"], body):
        gaps.append(NEXTJS_FRAMEWORK_GAP)
    return gaps


def _framework_required(body, pattern):
    return any(
        re.search(pattern, segment, re.I) and has(MANDATORY, segment) and not has(SOFT, segment)
        for segment in re.split(REQUIREMENT_CLAUSE_BREAK, body)
    )


def stack_qualifies(family: str, evidence: list[str], gaps: list[str]) -> bool:
    backend = any(item.startswith(("Node.js", "Python")) for item in evidence)
    frontend = any(item in {"Angular", "React", HTML_CSS_STACK} for item in evidence)
    if family == "backend":
        return backend or NESTJS_FRAMEWORK_GAP in gaps
    if family == "frontend":
        return frontend or NEXTJS_FRAMEWORK_GAP in gaps
    return (
        (backend and frontend)
        or (backend and NEXTJS_FRAMEWORK_GAP in gaps)
        or (frontend and NESTJS_FRAMEWORK_GAP in gaps)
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
    backend = any(item.startswith(("Node.js", "Python")) for item in found) or NESTJS_FRAMEWORK_GAP in gaps
    frontend = any(item in {"Angular", "React", HTML_CSS_STACK} for item in found)
    frontend = frontend or NEXTJS_FRAMEWORK_GAP in gaps
    if backend and frontend:
        return "fullstack"
    return "backend" if backend else "frontend" if frontend else "software"


UNSUPPORTED_STACKS = {
    "Java / Spring Boot": [r"\bjava\b", r"\bspring(?:\s*boot)?\b"],
    "PHP / Laravel": [r"\bphp\b", r"\blaravel\b"],
    "Go": [r"\bgolang\b", r"\bgo\s+(?:language|backend|development)\b"],
    ".NET / C#": [r"(?:^|[\s(])\.net\b", r"\bc#(?:\s|$|\))"],
    "Ruby / Rails": [r"\bruby\b", r"\bon\s+rails\b"],
    "C++": [r"\bc\+\+(?=\s|$|\))"],
    "Rust": [r"\brust\b"],
    "Scala": [r"\bscala\b"],
    "Kotlin": [r"\bkotlin\b"],
    "Elixir": [r"\belixir\b"],
    "Swift": [r"\bswift\b"],
    "Objective-C": [r"\bobjective[- ]c\b"],
    "Flutter": [r"\bflutter\b"],
    "Android": [r"\bandroid\b"],
    "iOS": [r"\bios\b"],
}
UNSUPPORTED_TITLE_STACKS = {
    "Java / Spring Boot": [r"\bjava\b", r"\bspring(?:\s*boot)?\b"],
    "PHP / Laravel": [r"\bphp\b", r"\blaravel\b", r"\bsymfony\b"],
    "Go": [r"\bgolang\b", r"\bgo\b"],
    ".NET / C#": [r"\basp\.net\b", r"\.net\b", r"\bc#(?=\s|$|\))"],
    "Ruby / Rails": [r"\bruby\b", r"\brails\b"],
    "C++": [r"\bc\+\+(?=\s|$|\))"],
    "Rust": [r"\brust\b"],
    "Scala": [r"\bscala\b"],
    "Kotlin": [r"\bkotlin\b"],
    "Elixir": [r"\belixir\b"],
    "Swift": [r"\bswift\b"],
    "Objective-C": [r"\bobjective[- ]c\b"],
    "Flutter": [r"\bflutter\b"],
    "Android": [r"\bandroid\b"],
    "iOS": [r"\bios\b"],
}
MANDATORY = [r"\b(?:must|required|mandatory|essential|need to have|proficient in)\b"]
SOFT = [r"\b(?:optional|preferred|nice to have|bonus|not required|not mandatory)\b"]


def unsupported_required(text: str) -> str:
    for segment in re.split(REQUIREMENT_CLAUSE_BREAK, text):
        problem = _required_stack(segment)
        if problem:
            return problem
    return ""


def title_has_supported_alternative(title: str, text: str) -> bool:
    for patterns in UNSUPPORTED_TITLE_STACKS.values():
        if not any(re.search(pattern, title, re.I) for pattern in patterns):
            continue
        if _text_has_alternative(title, patterns) or _text_has_alternative(text, patterns):
            return True
    return False


def _text_has_alternative(text, patterns):
    if _opening_only_stack(text, patterns):
        return False
    for segment in re.split(r"[!?;\n]|\.(?=\s+[A-Z])|\bbut\b", text):
        if not _unrelated_scope(segment) and _segment_has_alternative(segment, patterns):
            return True
    return False


def _unrelated_scope(segment):
    scopes = r"teams?|roles?|positions?|openings?|departments?|groups?|projects?|services?|products?|clients?|accounts?"
    unrelated = rf"\b(?:separate|another|different|other)\s+(?:{scopes})\b"
    shared = r"teams?|roles?|projects?|services?|products?"
    company_wide = (
        rf"\b(?:{shared})\b.{{0,40}}\b(?:company|organization)\b|\b(?:company|organization)\b.{{0,40}}\b(?:{shared})\b"
    )
    opening_specific = r"\bthis\s+(?:role|opening|position|job)\b.{0,80}\b(?:accepts?|can use|is open to|supports?)\b|\bfor this\s+(?:role|opening|position|job)\b"
    company_scope = re.search(company_wide, segment, re.I) and not re.search(opening_specific, segment, re.I)
    return bool(re.search(unrelated, segment, re.I) or company_scope)


def _opening_only_stack(text, patterns):
    clauses = re.split(r"[!?;,\n]|\.(?=\s+[A-Z])|\b(?:and|but|while)\b", text)
    for clause in clauses:
        opening = r"\bthis\s+(?:role|opening|position|job)\b|\bfor this\s+(?:role|opening|position|job)\b"
        if re.search(opening, clause, re.I) and not _segment_has_alternative(clause, patterns):
            if _stack_has_only(clause, patterns):
                return True
    return False


def _stack_has_only(clause, patterns):
    for pattern in patterns:
        only = rf"\bonly\s+(?:{pattern})|(?:{pattern})\s+only\b"
        if re.search(only, clause, re.I):
            return True
    return False


def _segment_has_alternative(segment, patterns):
    for pattern in patterns:
        match = re.search(pattern, segment, re.I)
        if match and _supported_alternative(segment, match):
            return True
    return False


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
    supported = r"(?:node|python|django|fastapi|express|angular|react)"
    before = segment[: match.start()]
    after = segment[match.end() :]
    left = re.search(rf"\b(?:{supported})\b.{{0,30}}\bor\s*$", before, re.I)
    right = re.match(rf"\s*or\b.{{0,30}}\b(?:{supported})\b", after, re.I)
    return bool(left or right)
