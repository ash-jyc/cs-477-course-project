"""Typed verb: look up one paper on https://arxiv.org by title (or arXiv id) and
return its metadata: authors, abstract, dates, subjects, comments, DOI, PDF URL.

Searches https://arxiv.org/search/?query="<title>"&searchtype=title, pages
through the newest-first results until the entry whose normalized title equals
the requested title is found, then reads the structured citation_* meta tags
and the abstract-page DOM at https://arxiv.org/abs/<id>. No login is involved.
"""

from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import sys
import time as _time
from dataclasses import asdict, dataclass
from typing import Literal, Optional
from urllib.parse import quote

from playwright.sync_api import (
    Page,
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)


@dataclass(frozen=True)
class GetPaperDetailsRequest:
    # Paper title. Matched case- and punctuation-insensitively against the
    # title of every search hit; the first row of an arXiv title search is
    # usually a newer paper reusing the phrase, so "first hit" is never used.
    title: str
    # Optional arXiv identifier such as "1706.03762" or "1706.03762v5". When
    # given, the search is skipped and the abstract page is opened directly;
    # `title` is then only echoed back.
    arxiv_id: Optional[str] = None
    # Candidate rows returned when no hit matches the title exactly.
    max_candidates: int = 10


@dataclass(frozen=True)
class ArxivCandidate:
    arxiv_id: str
    title: str
    authors: list[str]
    abs_url: str


@dataclass(frozen=True)
class ArxivPaper:
    arxiv_id: str
    version: Optional[str]
    title: str
    authors: list[str]
    abstract: str
    submitted: Optional[str]
    last_revised: Optional[str]
    subjects: list[str]
    comments: Optional[str]
    journal_ref: Optional[str]
    doi: Optional[str]
    abs_url: str
    pdf_url: str


@dataclass(frozen=True)
class GetPaperDetailsResult:
    query: str
    # "exact"          -> `paper` is set.
    # "no_exact_match" -> hits exist but none has the requested title;
    #                     `candidates` lists the closest ones.
    # "no_results"     -> arXiv reported no results for the title query.
    match_status: Literal["exact", "no_exact_match", "no_results"]
    total_hits: int
    paper: Optional[ArxivPaper]
    candidates: list[ArxivCandidate]


_SEARCH_URL = "https://arxiv.org/search/"
_ABS_URL = "https://arxiv.org/abs/{id}"
_PAGE_SIZE = 50
_MAX_PAGES = 4  # 200 rows; a quoted title query rarely exceeds one page.

# Filled from live reconnaissance (2026-09-15) against
# https://arxiv.org/search/?query=%22Attention+Is+All+You+Need%22&searchtype=title
#
#   <h1 class="title">Showing 1–50 of 70 results for title: ...</h1>
#       (absent -> h1 reads just "Search"; the count is the pagination oracle)
#   <li class="arxiv-result">
#     <p class="list-title"><a href="https://arxiv.org/abs/2609.13531">arXiv:2609.13531</a>
#     <p class="title ...">Attention Is All You Need (to Avoid ...)</p>
#     <p class="authors"><a>Jinyoung Jeong</a><a>...</a></p>
#   Zero results: <p>Sorry, your query for title: ... produced no results.</p>
#       -- the independent second signal for a genuine empty result.
#   Quoting the title ("...") turns the query into a phrase match (70 -> 36
#   hits) and is what the verb sends; results stay newest-first, so the
#   verb still pages with &start=N until the exact title shows up.
#
# Abstract page https://arxiv.org/abs/1706.03762 — structured source first:
#   <meta name="citation_title|citation_author (one per author)|citation_abstract|
#              citation_date|citation_online_date|citation_pdf_url|
#              citation_arxiv_id|citation_doi">
# DOM for what meta lacks:
#   <div class="dateline">[Submitted on 12 Jun 2017 (v1), last revised 2 Aug 2023 (this version, v7)]</div>
#   <td class="tablecell subjects">Computation and Language (cs.CL); Machine Learning (cs.LG)</td>
#   <td class="tablecell comments">15 pages, 5 figures</td>
#   <td class="tablecell jref">...</td>   <td class="tablecell arxivdoi"><a>doi.org/...</a></td>
# A bad id renders <h1>Article 1706.99999 not found</h1> and no citation_* meta.
_SEL = {
    "result": "li.arxiv-result",
    "result_id": "p.list-title a",
    "result_title": "p.title",
    "result_author": "p.authors a",
    "heading": "h1.title",
    "abs_title_meta": 'meta[name="citation_title"]',
    "dateline": "div.dateline",
    "subjects": "td.tablecell.subjects",
    "comments": "td.tablecell.comments",
    "jref": "td.tablecell.jref",
    "doi_link": "td.tablecell.arxivdoi a, td.tablecell.doi a",
}

_SEARCH_JS = r"""
(sel) => {
  const heading = document.querySelector(sel.heading)?.innerText?.trim() ?? '';
  const m = heading.match(/of\s+([\d,]+)\s+results/);
  const body = document.body.innerText || '';
  return {
    total: m ? parseInt(m[1].replace(/,/g, ''), 10) : null,
    no_results: /Sorry, your query .* produced no results/i.test(body),
    rows: Array.from(document.querySelectorAll(sel.result)).map(li => {
      const a = li.querySelector(sel.result_id);
      const idText = a?.textContent?.trim() ?? '';
      return {
        arxiv_id: idText.replace(/^arXiv:/i, '') || null,
        abs_url: a?.getAttribute('href') ?? null,
        title: li.querySelector(sel.result_title)?.textContent?.trim().replace(/\s+/g, ' ') ?? null,
        authors: Array.from(li.querySelectorAll(sel.result_author)).map(x => x.textContent.trim()),
      };
    }),
  };
}
"""

_ABS_JS = r"""
(sel) => {
  const meta = (n) => Array.from(document.querySelectorAll(`meta[name="${n}"]`)).map(m => m.content);
  const one = (n) => meta(n)[0] ?? null;
  const txt = (s) => document.querySelector(s)?.textContent?.trim().replace(/\s+/g, ' ') ?? null;
  return {
    not_found: /not found/i.test(document.querySelector('h1')?.innerText ?? ''),
    title: one('citation_title'),
    authors: meta('citation_author'),
    abstract: one('citation_abstract'),
    date: one('citation_date'),
    online_date: one('citation_online_date'),
    pdf_url: one('citation_pdf_url'),
    arxiv_id: one('citation_arxiv_id'),
    doi_meta: one('citation_doi'),
    dateline: txt(sel.dateline),
    subjects: txt(sel.subjects),
    comments: txt(sel.comments),
    jref: txt(sel.jref),
    doi_link: txt(sel.doi_link),
  };
}
"""


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _tokens(text: str) -> set[str]:
    return set(_norm(text).split())


def _search(page: Page, title: str) -> tuple[Optional[dict], int, list[dict]]:
    """Page through a quoted title search. Returns (exact_row, total, all_rows)."""
    want = _norm(title)
    rows_all: list[dict] = []
    total = 0
    for pg_i in range(_MAX_PAGES):
        url = (
            f"{_SEARCH_URL}?query={quote(chr(34) + title + chr(34))}&searchtype=title"
            f"&abstracts=hide&order=-announced_date_first&size={_PAGE_SIZE}&start={pg_i * _PAGE_SIZE}"
        )
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        try:
            page.wait_for_function(
                "(sel) => !!document.querySelector(sel.result) || "
                "/produced no results/i.test(document.body.innerText || '')",
                arg=_SEL, timeout=20000,
            )
        except PlaywrightTimeoutError:
            raise RuntimeError(
                f"arxiv get_paper_details: neither {_SEL['result']!r} rows nor the 'produced no "
                f"results' marker appeared at {page.url}. Selectors likely rotted."
            )
        data = page.evaluate(_SEARCH_JS, _SEL)
        if data["no_results"]:
            return None, 0, []
        if not data["rows"]:
            raise RuntimeError(
                f"arxiv get_paper_details: results page rendered no {_SEL['result']!r} rows and no "
                f"empty marker at {page.url}. Selectors likely rotted."
            )
        if all(r["title"] is None or r["arxiv_id"] is None for r in data["rows"]):
            raise RuntimeError(
                f"arxiv get_paper_details: rows present but none has a title and id at {page.url}. "
                "Selectors likely rotted."
            )
        total = data["total"] or len(data["rows"])
        rows_all.extend(r for r in data["rows"] if r["arxiv_id"])
        for r in data["rows"]:
            if r["title"] and _norm(r["title"]) == want:
                return r, total, rows_all
        if (pg_i + 1) * _PAGE_SIZE >= total:
            break
    return None, total, rows_all


def _read_abs(page: Page, arxiv_id: str) -> ArxivPaper:
    page.goto(_ABS_URL.format(id=arxiv_id), wait_until="domcontentloaded", timeout=30000)
    try:
        page.wait_for_function(
            "(sel) => !!document.querySelector(sel.abs_title_meta) || "
            "/not found/i.test(document.querySelector('h1')?.innerText ?? '')",
            arg=_SEL, timeout=20000,
        )
    except PlaywrightTimeoutError:
        raise RuntimeError(
            f"arxiv get_paper_details: {_SEL['abs_title_meta']!r} never appeared at {page.url}. "
            "Selectors likely rotted."
        )
    d = page.evaluate(_ABS_JS, _SEL)
    if d["not_found"]:
        raise RuntimeError(f"arxiv get_paper_details: arXiv reports no article {arxiv_id!r} at {page.url}")
    if not d["title"] or not d["authors"] or not d["abstract"]:
        raise RuntimeError(
            f"arxiv get_paper_details: citation meta tags incomplete at {page.url} "
            f"(title={bool(d['title'])}, authors={len(d['authors'])}, "
            f"abstract={bool(d['abstract'])}). Selectors likely rotted."
        )
    dateline = d["dateline"] or ""
    ver = re.search(r"this version, (v\d+)", dateline)
    if not ver:
        ver = re.search(r"\((v\d+)\)", dateline)
    revised = re.search(r"last revised (\d{1,2} \w+ \d{4})", dateline)
    submitted = re.search(r"Submitted on (\d{1,2} \w+ \d{4})", dateline)
    # meta authors are "Last, First"; the DOM order is the same, so flip them.
    authors = [
        " ".join(reversed([p.strip() for p in a.split(",", 1)])) if "," in a else a
        for a in d["authors"]
    ]
    doi = d["doi_meta"] or d["doi_link"]
    return ArxivPaper(
        arxiv_id=d["arxiv_id"] or arxiv_id,
        version=ver.group(1) if ver else None,
        title=d["title"].replace("\n", " ").strip(),
        authors=authors,
        abstract=" ".join(d["abstract"].split()),
        submitted=submitted.group(1) if submitted else d["date"],
        last_revised=revised.group(1) if revised else None,
        subjects=[s.strip() for s in (d["subjects"] or "").split(";") if s.strip()],
        comments=d["comments"],
        journal_ref=d["jref"],
        doi=doi,
        abs_url=_ABS_URL.format(id=d["arxiv_id"] or arxiv_id),
        pdf_url=d["pdf_url"] or f"https://arxiv.org/pdf/{d['arxiv_id'] or arxiv_id}",
    )


def get_paper_details(page: Page, request: GetPaperDetailsRequest) -> GetPaperDetailsResult:
    """Return one arXiv paper's metadata (authors, abstract, dates, subjects,
    comments, DOI, PDF URL) from https://arxiv.org, looked up by title.

    Runs a quoted title search at https://arxiv.org/search/ and pages through
    the newest-first hits until one whose title equals the requested title,
    ignoring case and punctuation, is found. The exact rule matters: famous
    titles are reused by newer papers that arXiv lists first. Pass `arxiv_id`
    (e.g. 1706.03762) to skip the search and open https://arxiv.org/abs/<id>
    directly. Metadata comes from the abstract page's citation meta tags plus
    its dateline, subjects, comments and DOI cells.

    No exact hit returns match_status "no_exact_match" with the closest
    candidates (id, title, authors) rather than a guess; retry with one of
    those titles or ids. A query arXiv answers with "produced no results"
    returns "no_results". arXiv is public; no login is needed.
    """
    title = request.title.strip()
    arxiv_id = (request.arxiv_id or "").strip()
    if not title and not arxiv_id:
        raise ValueError("title (or arxiv_id) must not be empty")
    if request.max_candidates <= 0:
        raise ValueError("max_candidates must be positive")

    if arxiv_id:
        arxiv_id = re.sub(r"^(arxiv:|https?://arxiv\.org/(abs|pdf)/)", "", arxiv_id, flags=re.I)
        paper = _read_abs(page, arxiv_id)
        return GetPaperDetailsResult(query=title or arxiv_id, match_status="exact",
                              total_hits=1, paper=paper, candidates=[])

    hit, total, rows = _search(page, title)
    if hit is None and total == 0:
        return GetPaperDetailsResult(query=title, match_status="no_results", total_hits=0,
                              paper=None, candidates=[])
    if hit is None:
        qt = _tokens(title)
        scored = sorted(
            (r for r in rows if r["title"]),
            key=lambda r: -len(qt & _tokens(r["title"])) / max(len(qt | _tokens(r["title"])), 1),
        )
        return GetPaperDetailsResult(
            query=title, match_status="no_exact_match", total_hits=total, paper=None,
            candidates=[
                ArxivCandidate(arxiv_id=r["arxiv_id"], title=r["title"], authors=r["authors"],
                               abs_url=r["abs_url"] or _ABS_URL.format(id=r["arxiv_id"]))
                for r in scored[: request.max_candidates]
            ],
        )
    paper = _read_abs(page, hit["arxiv_id"])
    return GetPaperDetailsResult(query=title, match_status="exact", total_hits=total,
                          paper=paper, candidates=[])


# ---------------------------------------------------------------------------
# CDP test harness. Prefer webverb_mcp.server.run_verb when the shared debug
# Chrome is already running: two Chromes cannot share one profile.
# ---------------------------------------------------------------------------


def _get_free_port() -> int:
    with socket.socket() as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def _find_chrome() -> str:
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("PROGRAMFILES", ""), "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("PROGRAMFILES(X86)", ""), "Google", "Chrome", "Application", "chrome.exe"),
    ]
    exe = next((c for c in candidates if os.path.isfile(c)), None)
    if not exe:
        raise FileNotFoundError("No Chrome executable found in standard locations")
    return exe


def _launch_chrome(port: int, profile_dir: str) -> subprocess.Popen:
    return subprocess.Popen(
        [_find_chrome(), f"--remote-debugging-port={port}", f"--user-data-dir={profile_dir}",
         "--no-first-run", "--no-default-browser-check"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def _get_ws_url(port: int, timeout: float = 20.0) -> str:
    from urllib.request import urlopen

    deadline = _time.time() + timeout
    last_err: Optional[Exception] = None
    while _time.time() < deadline:
        try:
            return json.loads(urlopen(f"http://127.0.0.1:{port}/json/version").read())["webSocketDebuggerUrl"]
        except Exception as e:  # noqa: BLE001
            last_err = e
            _time.sleep(0.5)
    raise TimeoutError(f"Chrome did not expose CDP endpoint: {last_err}")


if __name__ == "__main__":
    request = GetPaperDetailsRequest(title="Attention Is All You Need")
    port = _get_free_port()
    chrome_proc = _launch_chrome(port, os.path.expanduser("~/chrome-debug-profile"))
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.connect_over_cdp(_get_ws_url(port))
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.new_page()
            print(json.dumps(asdict(get_paper_details(page, request)), ensure_ascii=False, indent=2))
            browser.close()
    finally:
        try:
            chrome_proc.terminate()
            chrome_proc.wait(timeout=10)
        except Exception:  # noqa: BLE001
            pass
        sys.stdout.flush()
