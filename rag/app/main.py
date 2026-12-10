"""FastAPI web app: chat page, JSON API, sources, import record, health, admin import."""

from __future__ import annotations

import hmac
import html
import json
import re
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from urllib.parse import quote

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from .answer import AnswerResult, answer_question
from .config import Settings, load_settings
from .db import connect
from .facts import STATUS_LABEL, latest_tournament, slug
from .importer import run_import
from .providers import GeminiEmbedder, GeminiGenerator

FAN_NOTICE = (
    "This content is unofficial Fan Content permitted under and not endorsed or approved by Elestrals. "
    "Portions of the materials used are the property of Elestrals LLC. All rights reserved by Elestrals LLC. "
    'For more information, see the <a href="https://www.elestrals.com/fan-content-policy">Elestrals Fan Content Policy</a>.'
)

EXAMPLES = [
    "Who won the last tournament?",
    "Which decks run Neandersloth CoKhione?",
    "How many copies of Gorgon's Gaze were in the October 24 Premier winning deck?",
    "What archetype won the 2026 World Championship?",
    "What is a Hestia Spiders deck?",
]
# Questions the sources can't answer. The app should say so instead of guessing.
OUTSIDE_EXAMPLES = [
    "Who won the January 23, 2027 Premier?",
    "Which deck will win the next Premier?",
    "What is the card text of Hermes' Trickery?",
]
STATIC_DIR = Path(__file__).parent / "static"
ELEMENTS = {"fire", "water", "earth", "wind", "thunder", "frost", "lunar", "solar"}


class RateLimiter:
    """In-memory limits: per visitor per minute, and for the whole site per day."""

    def __init__(self, per_minute: int, per_day: int):
        self.per_minute, self.per_day = per_minute, per_day
        self.hits: dict[str, deque] = defaultdict(deque)
        self.day, self.day_count = "", 0
        self.lock = threading.Lock()

    def allow(self, key: str) -> tuple[bool, str]:
        now = time.time()
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with self.lock:
            if today != self.day:
                self.day, self.day_count = today, 0
            if self.day_count >= self.per_day:
                return False, "The daily question limit for this demo has been reached. Please try again tomorrow."
            window = self.hits[key]
            while window and now - window[0] > 60:
                window.popleft()
            if len(window) >= self.per_minute:
                return False, "Too many questions in the last minute. Please wait a moment."
            window.append(now)
            self.day_count += 1
            return True, ""


def create_app(settings: Settings | None = None, embedder=None, generator=None, conn=None) -> FastAPI:
    settings = settings or load_settings()
    conn = conn or connect(settings.db_path)
    if embedder is None and settings.gemini_api_key:
        embedder = GeminiEmbedder(settings.gemini_api_key, settings.embed_model, settings.embed_dims, settings.gemini_base_url)
    if generator is None and settings.gemini_api_key:
        generator = GeminiGenerator(settings.gemini_api_key, settings.gen_model, settings.gemini_base_url)
    limiter = RateLimiter(settings.per_ip_per_minute, settings.global_per_day)
    db_lock = threading.Lock()
    app = FastAPI(title="Elestrals Meta Assistant", docs_url=None, redoc_url=None)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    def client_key(request: Request) -> str:
        # Traefik appends the real client address last; earlier entries can be forged by the client.
        forwarded = request.headers.get("x-forwarded-for", "")
        return forwarded.split(",")[-1].strip() or (request.client.host if request.client else "unknown")

    def ask(question: str, request: Request) -> AnswerResult | str:
        question = " ".join(question.split())
        if not question:
            return "Please type a question."
        if len(question) > settings.max_question_chars:
            return f"Please keep questions under {settings.max_question_chars} characters."
        ok, message = limiter.allow(client_key(request))
        if not ok:
            return message
        with db_lock:
            return answer_question(conn, question, embedder, generator, settings.top_k)

    def require_admin(authorization: str | None) -> None:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Admin token required")
        if not settings.admin_token or not hmac.compare_digest(authorization[7:], settings.admin_token):
            raise HTTPException(status_code=403, detail="Not allowed")

    @app.get("/health")
    def health() -> dict:
        with db_lock:
            chunks = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            embedded = conn.execute("SELECT COUNT(*) FROM chunks WHERE embedding IS NOT NULL").fetchone()[0]
            sources = conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
            last = conn.execute("SELECT finished_at FROM import_runs ORDER BY id DESC LIMIT 1").fetchone()
        return {
            "status": "ok", "commit": settings.commit, "sources": sources, "chunks": chunks,
            "chunks_with_embeddings": embedded, "last_import": last[0] if last else None,
            "embed_model": getattr(embedder, "model", None), "generation_model": getattr(generator, "model", None),
        }

    @app.get("/api/ask")
    def api_ask(q: str, request: Request):
        result = ask(q, request)
        if isinstance(result, str):
            status = 429 if "limit" in result.lower() or "too many" in result.lower() else 400
            return JSONResponse({"error": result}, status_code=status)
        return {
            "question": result.question, "answer": result.answer, "status": result.status,
            "citations": result.citations, "removed_citations": result.removed_citations,
            "coverage": result.coverage, "model": result.model, "warnings": result.warnings,
            "retrieval_mode": result.retrieval.mode if result.retrieval else None,
            "keyword_hits": result.retrieval.keyword_hits if result.retrieval else [],
            "vector_hits": [(i, round(s, 4)) for i, s in (result.retrieval.vector_hits if result.retrieval else [])],
            "evidence": [
                {"id": e.id, "kind": e.kind, "source_id": e.source_id, "status": e.status, "text": e.text, "scores": e.scores}
                for e in result.evidence
            ],
            "commit": settings.commit,
        }

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request, q: str = "") -> str:
        body = _ask_form(q)
        if q:
            result = ask(q, request)
            body += f'<p class="notice" role="alert">{html.escape(result)}</p>' if isinstance(result, str) else _render_answer(result, q)
            body += _examples()
        else:
            body += _examples()
            with db_lock:
                body += _intro(conn)
        return _page("Ask", body, settings.commit, "/")

    @app.get("/sources", response_class=HTMLResponse)
    def sources() -> str:
        with db_lock:
            rows = conn.execute("SELECT * FROM sources ORDER BY id").fetchall()
        items = "".join(
            f"<tr><td><a href='/sources/{quote(r['id'])}'>{html.escape(r['id'])}</a></td><td>{html.escape(r['title'])}</td>"
            f"<td>{html.escape(r['owner'])}</td><td class='{_status_class(r['status'])}'>{html.escape(STATUS_LABEL.get(r['status'], r['status']))}</td>"
            f"<td>v{r['version']}, checked {html.escape(r['checked'] or '')}</td></tr>"
            for r in rows
        )
        body = (
            "<h1>Sources</h1><p>Everything the assistant can cite. Each source has a stable ID, an owner, a permission basis and a verification status.</p>"
            "<div class='table-wrap'><table><thead><tr><th>ID</th><th>Source</th><th>Owner</th><th>Status</th><th>Version</th></tr></thead>"
            f"<tbody>{items}</tbody></table></div><p><a href='/import-record'>See the import record</a></p>"
        )
        return _page("Sources", body, settings.commit, "/sources")

    @app.get("/sources/{source_id}", response_class=HTMLResponse)
    def source_detail(source_id: str) -> str:
        with db_lock:
            src = conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()
            if src is None:
                raise HTTPException(status_code=404, detail="Unknown source")
            chunks = conn.execute("SELECT * FROM chunks WHERE source_id = ? ORDER BY ord", (source_id,)).fetchall()
            tournaments = conn.execute("SELECT * FROM tournaments WHERE source_id = ?", (source_id,)).fetchall()
            placements = conn.execute("SELECT * FROM placements WHERE source_id = ? ORDER BY rowid", (source_id,)).fetchall()
            decks = conn.execute("SELECT * FROM decks WHERE source_id = ?", (source_id,)).fetchall()
            cards = conn.execute("SELECT * FROM deck_cards WHERE source_id = ? ORDER BY deck_id, section, card_name", (source_id,)).fetchall()
            bosses = conn.execute("SELECT * FROM archetype_bosses WHERE source_id = ? ORDER BY archetype", (source_id,)).fetchall()
        e = html.escape
        parts = [
            f"<h1>{e(src['title'])}</h1>",
            "<dl class='meta'>",
            f"<dt>Source ID</dt><dd><code>{e(src['id'])}</code> (version {src['version']})</dd>",
            f"<dt>Original</dt><dd><a href='{e(src['original_url'])}'>{e(src['original_url'])}</a></dd>",
            f"<dt>Owner</dt><dd>{e(src['owner'])}</dd><dt>Permission</dt><dd>{e(src['permission'])}</dd>",
            f"<dt>Verification</dt><dd class='{_status_class(src['status'])}'>{e(STATUS_LABEL.get(src['status'], src['status']))}</dd>",
            f"<dt>Published / checked</dt><dd>{e(src['published'] or '?')} / {e(src['checked'] or '?')}</dd>",
            f"<dt>Imported</dt><dd>{e(src['imported_at'])}</dd></dl>",
            "<h2>Stored text chunks</h2>",
        ]
        for c in chunks:
            parts.append(
                f"<section class='chunk' id='{e(c['id'].split('#')[1])}'><h3>{e(c['heading'].split(' > ')[-1])}</h3><p class='small'><code>{e(c['id'])}</code></p>"
                f"<p>{e(c['text'])}</p><p class='small'>Embedding: {e(c['embed_model'] or 'none')}</p></section>"
            )
        if tournaments or placements or decks or bosses:
            parts.append("<h2>Structured records</h2>")
        for t in tournaments:
            parts.append(f"<p class='rec' id='tournament-{slug(t['id'])}'><strong>{e(t['name'])}</strong>: {e(t['date_start'] or '?')} to {e(t['date_end'] or '?')}"
                         f"{', ' + str(t['participants']) + ' participants' if t['participants'] else ''}.{' ' + e(t['date_note']) if t['date_note'] else ''}</p>")
        for p in placements:
            parts.append(f"<p class='rec' id='placement-{slug(p['id'])}'><span class='place'>{e(p['placement'])}</span> "
                         f"<strong>{e(p['archetype'] or 'Archetype not labeled')}</strong> {_pips(p['elements'])}"
                         f"{'<br><span class=small>' + e(p['note']) + '</span>' if p['note'] else ''}</p>")
        for d in decks:
            rows = "".join(f"<tr><td>{e(c['section'])}</td><td>{e(c['card_name'])}</td><td>{e(c['set_code'] or '')}</td><td>{c['qty']}</td></tr>" for c in cards if c["deck_id"] == d["id"])
            parts.append(f"<section class='rec' id='deck-{slug(d['id'])}'><h3>Decklist: {e(d['placement'])} place ({'complete' if d['complete'] else 'partial'})</h3>"
                         f"<p><a href='{e(d['original_url'] or '')}'>Original decklist</a></p><div class='table-wrap'><table><thead><tr><th>Section</th><th>Card</th><th>Set</th><th>Qty</th></tr></thead><tbody>{rows}</tbody></table></div></section>")
        for boss in sorted({b["boss"] for b in bosses}):
            users = sorted(b["archetype"] for b in bosses if b["boss"] == boss)
            parts.append(f"<p class='rec' id='boss-{slug(boss)}'><strong>{e(boss)}</strong> is played by: {e(', '.join(users))}</p>")
        for archetype in sorted({b["archetype"] for b in bosses}):
            plays = sorted(b["boss"] for b in bosses if b["archetype"] == archetype)
            parts.append(f"<p class='rec' id='archetype-{slug(archetype)}'><strong>{e(archetype)}</strong> plays: {e(', '.join(plays))}</p>")
        return _page(src["title"], "".join(parts), settings.commit, "/sources")

    @app.get("/import-record", response_class=HTMLResponse)
    def import_record() -> str:
        with db_lock:
            runs = conn.execute("SELECT * FROM import_runs ORDER BY id DESC").fetchall()
        rows = []
        for r in runs:
            rep = json.loads(r["report"])
            srcs = rep.get("sources", [])
            new = sum(x.get("new", 0) for x in srcs)
            changed = sum(x.get("changed", 0) for x in srcs)
            unchanged = sum(x.get("unchanged", 0) for x in srcs)
            embedded = (rep.get("embedding") or {}).get("embedded_now", 0)
            rows.append(
                f"<tr><td><a href='#run-{r['id']}'>{r['id']}</a></td><td>{html.escape(r['finished_at'] or '')}</td>"
                f"<td><code>{html.escape((r['commit_sha'] or '')[:7])}</code></td><td>{html.escape(r['corpus_version'] or '')}</td>"
                f"<td>{len(srcs)}</td><td>{new}</td><td>{changed}</td><td>{unchanged}</td><td>{embedded}</td></tr>"
            )
        table = (
            "<div class='table-wrap'><table><thead><tr><th>Run</th><th>Finished (UTC)</th><th>Commit</th><th>Corpus</th>"
            "<th>Sources</th><th>New chunks</th><th>Changed</th><th>Unchanged</th><th>Embedded</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>"
        )
        details = "".join(
            f"<details class='run' id='run-{r['id']}'{' open' if i == 0 else ''}><summary>Run {r['id']} full report</summary>"
            f"<pre>{html.escape(json.dumps(json.loads(r['report']), indent=2))}</pre></details>"
            for i, r in enumerate(runs)
        )
        intro = ("<h1>Import record</h1><p>Every import run stored in this app's database, newest first. The import runs each time "
                 "the app starts, so this list also shows that the database survives restarts and updates. A repeat import with no "
                 "data changes should show 0 new, 0 changed and 0 embedded.</p>")
        return _page("Import record", intro + table + "<h2>Full reports</h2>" + details, settings.commit, "/import-record")

    @app.post("/admin/import")
    def admin_import(authorization: str | None = Header(default=None)) -> dict:
        require_admin(authorization)
        with db_lock:
            return run_import(conn, settings.corpus_dir, embedder, settings.commit)

    return app


GEM = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1 23 12 12 23 1 12Z" fill="#efb34b"/><path d="M12 6 18 12 12 18 6 12Z" fill="#16122f"/></svg>'


def _page(title: str, body: str, commit: str, current: str = "") -> str:
    def nav(href: str, label: str) -> str:
        cur = ' aria-current="page"' if href == current else ""
        return f'<a href="{href}"{cur}>{label}</a>'

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · Elestrals Meta Assistant</title>
<meta name="theme-color" content="#16122f">
<link rel="preload" href="/static/fonts/Tektur-Medium.woff" as="font" type="font/woff" crossorigin>
<link rel="stylesheet" href="/static/app.css">
<link rel="icon" href="https://xenoshin.com/favicon.svg" type="image/svg+xml"></head>
<body><a class="skip" href="#main">Skip to content</a>
<header><div class="wrap"><nav aria-label="Main"><a class="brand" href="/">{GEM}Elestrals Meta Assistant</a>
{nav("/", "Ask")}{nav("/sources", "Sources")}{nav("/import-record", "Import record")}<a href="https://xenoshin.com/projects/elestrals-rag.html">About this project</a></nav></div></header>
<main id="main" class="wrap">{body}</main>
<footer><div class="wrap"><p class="small">{FAN_NOTICE}</p>
<p class="small">Built by Peter Balasis (<a href="https://xenoshin.com">xenoshin.com</a>) for NJIT IS373. Source code: <a href="https://github.com/pb392/xenoshin-site">pb392/xenoshin-site</a>. Running commit <code>{html.escape(commit[:12])}</code>.</p></div></footer>
</body></html>"""


def _ask_form(q: str) -> str:
    return f"""<section class="ask-hero"><h1>Ask about the Elestrals meta</h1>
<p class="lead">Answers come only from imported tournament results, decklists and notes, and every answer links to the passage it used. If the sources don't cover a question, it says so.</p>
<form method="get" action="/" class="askbar"><label for="q">Your question</label>
<div class="row"><input id="q" name="q" type="text" maxlength="300" required value="{html.escape(q)}" placeholder="Who won the last tournament?">
<button type="submit">Ask</button></div></form></section>"""


def _examples() -> str:
    def chips(items: list[str]) -> str:
        return "".join(f'<li><a href="/?q={quote(x)}">{html.escape(x)}</a></li>' for x in items)

    return (
        '<section class="examples" aria-label="Example questions">'
        f'<div><h2>Try a question the sources answer</h2><ul class="chips">{chips(EXAMPLES)}</ul></div>'
        f'<div><h2>Or one they can\'t, to see it say so</h2><ul class="chips outside">{chips(OUTSIDE_EXAMPLES)}</ul></div></section>'
    )


def _intro(conn) -> str:
    n_sources = conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
    n_events = conn.execute("SELECT COUNT(*) FROM tournaments").fetchone()[0]
    n_decks = conn.execute("SELECT COUNT(*) FROM decks").fetchone()[0]
    latest = latest_tournament(conn)
    latest_txt = f"{html.escape(latest['name'])} ({html.escape(latest['date_end'] or latest['date_start'] or '')})" if latest else "none yet"
    return f"""<section aria-labelledby="how"><h2 id="how">How an answer is made</h2>
<ol class="steps">
<li><span class="n" aria-hidden="true">1</span><h3>Search</h3><p>Your question is matched against the imported text by keywords and by meaning.</p></li>
<li><span class="n" aria-hidden="true">2</span><h3>Look up</h3><p>Exact facts, like card counts and which decks play a boss, come from database tables.</p></li>
<li><span class="n" aria-hidden="true">3</span><h3>Write</h3><p>Google Gemini writes a short answer using only that evidence.</p></li>
<li><span class="n" aria-hidden="true">4</span><h3>Check</h3><p>Citations that don't match the evidence are removed. An answer with none left is withheld.</p></li>
</ol>
<ul class="facts">
<li><b>{n_sources}</b>sources, each with an owner and permission</li>
<li><b>{n_events}</b>events with results</li>
<li><b>{n_decks}</b>complete winning decklists</li>
</ul>
<p class="small">Latest imported event: {latest_txt}. <a href="/sources">See every source</a>.</p></section>"""


def _excerpt(text: str, limit: int = 320) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit].rsplit(" ", 1)[0] + "…"


def _status_class(status: str) -> str:
    return {"externally_verified": "verified", "author_knowledge": "author"}.get(status, "")


def _pips(elements_json: str | None) -> str:
    items = json.loads(elements_json or "{}")
    if not items:
        return ""
    pips = "".join(
        f'<span class="pip {k.lower() if k.lower() in ELEMENTS else ""}">{html.escape(k)} {int(v)}</span>' for k, v in items.items()
    )
    return f'<span class="pips">{pips}</span>'


def _cite_link(evidence_id: str) -> str:
    source_id, _, anchor = evidence_id.partition("#")
    return f"/sources/{quote(source_id)}#{quote(anchor)}"


def _render_answer(r: AnswerResult, question: str = "") -> str:
    e = html.escape
    numbers = {cid: i for i, cid in enumerate(r.citations, 1)}
    by_id = {ev.id: ev for ev in r.evidence}

    def cite_group(m: "re.Match[str]") -> str:
        ids = [x.strip() for x in re.split(r"[;,]", html.unescape(m.group(1)))]
        if not ids or any(x not in numbers for x in ids):
            return m.group(0)
        return "".join(
            f'<a class="cite" href="{_cite_link(x)}" aria-label="Source {numbers[x]}: {e(x)}">{numbers[x]}</a>' for x in ids
        )

    text = re.sub(r"\[([^\[\]]+)\]", cite_group, e(r.answer))
    used = "".join(
        f"<li><a href='{_cite_link(cid)}'>{e(cid)}</a> <span class='{_status_class(by_id[cid].status) if cid in by_id else ''}'>"
        f"{e(by_id[cid].status_label) if cid in by_id else ''}</span>"
        f"{'<blockquote>' + e(_excerpt(by_id[cid].text)) + '</blockquote>' if cid in by_id else ''}</li>"
        for cid in r.citations
    )
    used_html = f"<h3>Passages used</h3><ol class='used'>{used}</ol>" if used else ""
    status_note = {
        "answered": "Answer checked: every citation matches retrieved evidence.",
        "insufficient": "The model reported that the evidence does not answer this question.",
        "withheld": "The model's answer cited no retrieved evidence, so it was withheld.",
        "no_sources": "No sources matched this question.",
        "generation_unavailable": "Answer generation is off; showing retrieved evidence only.",
        "error": "The answer service failed; showing retrieved evidence only.",
    }.get(r.status, r.status)
    warnings = "".join(f"<li>{e(w)}</li>" for w in r.warnings)
    rows = "".join(
        f"<tr><td><a href='{_cite_link(ev.id)}'><code>{e(ev.id)}</code></a></td><td>{e(ev.kind)}</td><td>{e(ev.status_label)}</td>"
        f"<td>{e(ev.text)}</td><td class='small'>{e(', '.join(f'{k} {v}' for k, v in ev.scores.items()))}</td></tr>"
        for ev in r.evidence
    )
    trace = (
        f"<details class='trace'><summary>How this answer was found (trace)</summary>"
        f"<p>Retrieval mode: {e(r.retrieval.mode if r.retrieval else '')} · model: {e(r.model or 'none')}</p>"
        f"<div class='table-wrap'><table><thead><tr><th>Evidence ID</th><th>Type</th><th>Status</th><th>Text sent to the model</th><th>Scores</th></tr></thead><tbody>{rows}</tbody></table></div>"
        f"<p class='small'>The full prompt sent to the model:</p><pre>{e(r.prompt) if r.prompt else '(no model call)'}</pre></details>"
    )
    return (
        f"<section class='answer' aria-live='polite'><div class='answer-head'><h2>Answer</h2>"
        f"<p class='status status-{e(r.status)}'>{e(status_note)}</p></div>"
        f"{'<p class=question>You asked: ' + e(question) + '</p>' if question else ''}"
        f"<p class='answer-text'>{text}</p>{used_html}"
        f"{'<ul class=small>' + warnings + '</ul>' if warnings else ''}"
        f"<p class='small coverage'>{e(r.coverage)}</p></section>{trace}"
    )
