"""Shared HTML-to-text parsing for untrusted public listing content."""

import html
from bs4 import BeautifulSoup


def plain_text(value, separator=" "):
    text = html.unescape(str(value or ""))
    if "<" not in text:
        return text
    document = BeautifulSoup(text, "html.parser")
    for element in document.find_all(["script", "style"]):
        element.decompose()
    return document.get_text(separator, strip=True)


def clean_html(value):
    return " ".join(plain_text(value).split())
