"""Extract experience requirements while preserving the employer's evidence."""

from __future__ import annotations
import html
import re
from dataclasses import dataclass

_NUMBER = r"(?:\d+(?:\.\d+)?|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
_NUMBERS = {
    name: float(index)
    for index, name in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())
}
_RANGE = re.compile(rf"(?P<low>{_NUMBER})\s*(?:-|–|—|to)\s*(?P<high>{_NUMBER})\s*\+?\s*(?:years?|yrs?)\b", re.I)
_SINGLE = re.compile(rf"(?P<n>{_NUMBER})\s*(?:\+|plus)?\s*(?:years?|yrs?)\b", re.I)
_CONTEXT = re.compile(
    r"experience|experienced|professional background|work background|(?:software|backend|frontend|development|programming)\s+experience",
    re.I,
)
_SOFT = re.compile(
    r"\b(?:preferred|preferably|ideally|desirable|desired|nice[- ]to[- ]have|a plus|bonus|advantage|asset|helpful|not required|not mandatory|not essential|optional|not necessary|beneficial)\b",
    re.I,
)


@dataclass(frozen=True, slots=True)
class ExperienceMention:
    minimum_years: float
    maximum_years: float
    kind: str
    evidence: str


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
    value = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", value or "")
    value = html.unescape(re.sub(r"(?s)<[^>]+>", " ", value))
    return [s.strip(" -•\t") for s in re.split(r"[\r\n•▪●◦]+|(?<=[.!?;])\s+", value) if s.strip()]


def _has_context(segment, match):
    window = segment[max(0, match.start() - 100) : match.end() + 110]
    return bool(_CONTEXT.search(window))


def _mentions(segment):
    occupied = []
    for match in _RANGE.finditer(segment):
        low, high = _number(match["low"]), _number(match["high"])
        if _has_context(segment, match) and 0 <= low <= high <= 40:
            occupied.append(match.span())
            yield low, high
    for match in _SINGLE.finditer(segment):
        years = _number(match["n"])
        if not any(start <= match.start() < end for start, end in occupied):
            if _has_context(segment, match) and 0 <= years <= 40:
                yield years, years


def assess_experience(description: str) -> ExperienceAssessment:
    mentions = []
    for segment in _segments(description):
        kind = "preferred" if _SOFT.search(segment) else "required"
        mentions.extend(ExperienceMention(low, high, kind, segment[:260]) for low, high in _mentions(segment))
    return ExperienceAssessment(tuple(dict.fromkeys(mentions)))
