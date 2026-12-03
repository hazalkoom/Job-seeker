"""Bounded, robots-aware crawling of configured public career websites."""

from collections import deque
from dataclasses import dataclass, field
import logging
import re
import time
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser
import httpx
from bs4 import BeautifulSoup
from app.config import settings
from app.sources.common import collect_boards, get_response
from app.sources.structured import parse_posting, structured_jobs
from app.urls import canonical_job_url

LOG = logging.getLogger(__name__)


@dataclass
class Crawl:
    company: str
    seed: str
    robots: RobotFileParser
    queue: deque = field(default_factory=deque)
    visited: set = field(default_factory=set)
    jobs: list = field(default_factory=list)


def _robots(seed):
    parsed = urlsplit(seed)
    url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    robots = RobotFileParser(url)
    try:
        robots.parse(get_response(url).text.splitlines())
    except httpx.HTTPStatusError as exc:
        robots.parse([] if exc.response.status_code == 404 else ["User-agent: *", "Disallow: /"])
    except httpx.HTTPError:
        robots.parse(["User-agent: *", "Disallow: /"])
    return robots


def _links(html, page_url, seed):
    links = [
        canonical_job_url(urljoin(page_url, str(a["href"])))
        for a in BeautifulSoup(html, "html.parser").select("a[href]")
    ]
    host = urlsplit(seed).hostname
    return sorted(
        {
            url
            for url in links
            if urlsplit(url).scheme in {"https", "http"}
            and urlsplit(url).hostname == host
            and re.search(r"jobs?|careers?|positions?|openings?|vacanc", url, re.I)
            and not re.search(r"login|sign.?in|privacy|terms|/apply(?:[/?]|$)", url, re.I)
        }
    )


def _read_page(state, url, depth):
    if not state.robots.can_fetch("PersonalJobHunter", url):
        return
    delay = max(settings.career_page_delay, state.robots.crawl_delay("PersonalJobHunter") or 0)
    time.sleep(delay)
    response = get_response(url)
    if urlsplit(str(response.url)).hostname != urlsplit(state.seed).hostname or len(response.content) > 2_000_000:
        return
    state.jobs.extend(
        job for item in structured_jobs(response.text) if (job := parse_posting(item, state.company, url))
    )
    if depth < settings.career_page_depth:
        state.queue.extend(
            (link, depth + 1) for link in _links(response.text, url, state.seed) if link not in state.visited
        )


def _crawl_site(company, seed):
    state = Crawl(company, seed, _robots(seed), deque([(canonical_job_url(seed), 0)]))
    while state.queue and len(state.visited) < settings.career_page_limit:
        url, depth = state.queue.popleft()
        if url in state.visited:
            continue
        state.visited.add(url)
        try:
            _read_page(state, url, depth)
        except (httpx.HTTPError, ValueError):
            LOG.warning("Career page failed on %s", urlsplit(seed).hostname)
    return state.jobs


def fetch_jobs():
    return collect_boards(settings.career_pages, _crawl_site)
