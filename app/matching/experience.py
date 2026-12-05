"""Extract experience requirements while preserving the employer's evidence."""

from __future__ import annotations
import re
from dataclasses import dataclass
from app.text import plain_text

_NUMBER = r"(?:\d+(?:\.\d+)?|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
_NUMBERS = {
    name: float(index)
    for index, name in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())
}
_RANGE = re.compile(rf"(?P<low>{_NUMBER})\s*(?:-|–|—|to)\s*(?P<high>{_NUMBER})\s*\+?\s*(?:years?|yrs?)\b", re.I)
_SINGLE = re.compile(rf"(?P<n>{_NUMBER})\s*(?:\+|plus)?\s*(?:years?|yrs?)\b", re.I)
_CONTEXT = re.compile(
    r"experience|experienced|professional background|work background|"
    r"(?:software|backend|frontend|development|programming)\s+experience",
    re.I,
)
_SOFT = re.compile(
    r"\b(?:preferred|preferably|ideally|desirable|desired|nice[- ]to[- ]have|a plus|bonus|advantage|asset|helpful|"
    r"not required|not mandatory|not essential|optional|not necessary|beneficial)\b",
    re.I,
)
_REQUIRED = re.compile(r"(?<!not )\b(?:required|requires|mandatory|essential|must|at least)\b", re.I)
_OPEN_PREFIX = re.compile(r"\b(?:at least|minimum(?: of)?|more than)\s*$", re.I)
_OPEN_SUFFIX = re.compile(r"^\s*(?:\+|plus\b|or more\b|and above\b|minimum\b)", re.I)
_SENTENCE_SEPARATOR = re.compile(r"[.!?]\s+")


@dataclass(frozen=True, slots=True)
class ExperienceMention:
    minimum_years: float
    maximum_years: float
    kind: str
    evidence: str
    bounded: bool = True


@dataclass(frozen=True, slots=True)
class ExperienceAssessment:
    mentions: tuple[ExperienceMention, ...]

    @property
    def maximum_required_years(self):
        return max((m.maximum_years for m in self.mentions if m.kind == "required"), default=None)

    @property
    def maximum_preferred_years(self):
        return max((m.maximum_years for m in self.mentions if m.kind == "preferred"), default=None)

    @property
    def required_evidence(self):
        return tuple(dict.fromkeys(m.evidence for m in self.mentions if m.kind == "required"))

    @property
    def preferred_evidence(self):
        return tuple(dict.fromkeys(m.evidence for m in self.mentions if m.kind == "preferred"))


def _number(value):
    return _NUMBERS[value.casefold()] if value.casefold() in _NUMBERS else float(value)


def _segments(value):
    text = plain_text(value, separator="\n")
    pattern = r"[\r\n•▪●◦]+"
    return [segment.strip(" -•\t") for segment in re.split(pattern, text, flags=re.I) if segment.strip()]


def _has_context(segment, match):
    window = segment[max(0, match.start() - 100) : match.end() + 110]
    return bool(_CONTEXT.search(window))


def _mentions(segment):
    occupied = []
    for match in _RANGE.finditer(segment):
        low, high = _number(match["low"]), _number(match["high"])
        if _has_context(segment, match) and 0 <= low <= high <= 40:
            occupied.append(match.span())
            yield _mention(segment, match, low, high)
    for match in _SINGLE.finditer(segment):
        years = _number(match["n"])
        if not any(start <= match.start() < end for start, end in occupied):
            if _has_context(segment, match) and 0 <= years <= 40:
                yield _mention(segment, match, years, years)


def _mention(segment, match, low, high):
    evidence = segment[max(0, match.start() - 90) : match.end() + 100][:260]
    return low, high, not _open_ended(segment, match), evidence, _kind(segment, match)


def _kind(segment, match):
    sentence_start, sentence_end = _sentence_bounds(segment, match)
    start = max(sentence_start, match.start() - 45)
    nearby = segment[start : min(sentence_end, match.end() + 55)]
    following = _markers(_SOFT, _REQUIRED, nearby, start, match.end(), True)
    return min(following)[1] if following else _previous_kind(segment, start, match.start())


def _sentence_bounds(segment, match):
    before = list(_SENTENCE_SEPARATOR.finditer(segment[: match.start()]))
    after = _SENTENCE_SEPARATOR.search(segment, match.end())
    start = before[-1].end() if before else 0
    end = after.start() if after else len(segment)
    return start, end


def _markers(soft, required, nearby, offset, position, following):
    patterns = ((soft, "preferred"), (required, "required"))
    found = []
    for pattern, kind in patterns:
        for match in pattern.finditer(nearby):
            if (match.start() + offset >= position) == following:
                found.append((match.start() + offset - position, kind))
    return found


def _previous_kind(segment, start, position):
    nearby = segment[start:position]
    found = _markers(_SOFT, _REQUIRED, nearby, start, position, False)
    return min(found)[1] if found else "required"


def _open_ended(segment, match):
    before = segment[max(0, match.start() - 40) : match.start()]
    after = segment[match.end() : match.end() + 40]
    marked = "+" in match.group() or bool(re.search(r"\bplus\b", match.group(), re.I))
    return marked or bool(_OPEN_PREFIX.search(before)) or bool(_OPEN_SUFFIX.search(after))


def assess_experience(description: str) -> ExperienceAssessment:
    mentions = []
    for segment in _segments(description):
        mentions.extend(
            ExperienceMention(low, high, kind, evidence, bounded)
            for low, high, bounded, evidence, kind in _mentions(segment)
        )
    return ExperienceAssessment(tuple(dict.fromkeys(mentions)))
