"""Write the project card rows into the portfolio pages.

One list of projects feeds the home page row and the "Choose another project"
row at the bottom of every project page, so the two never drift apart.
Run: python scripts/build_cards.py  (CI runs it with --check to make sure the
pages are up to date).
"""
import hashlib
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "portfolio"

PROJECTS = [
    {"slug": "elestrals", "href": "/projects/elestrals-rag.html", "name": "Elestrals Meta Assistant",
     "gem": ("live", "Live app"), "line": "Answers card-game questions and cites the exact result behind each answer."},
    {"slug": "stellar", "href": "/projects/stellar.html", "name": "Team Stellar game",
     "gem": ("progress", "Team, Unity"), "line": "Puzzles, dialogue and an objective database for a hotel puzzle game."},
    {"slug": "pipeline", "href": "/projects/ci-cd.html", "name": "Release pipeline",
     "gem": ("done", "Done"), "line": "Nothing reached users until unit, integration and browser tests passed."},
    {"slug": "marketforge", "href": "/projects/group.html", "name": "MarketForge AI",
     "gem": ("progress", "IS373 group"), "line": "My tests found two gaps in our listing tool; the team fixed both."},
    {"slug": "cpp", "href": "/about.html#next", "name": "Next: C++ tool",
     "gem": ("planned", "Planned"), "line": "Every studio posting I studied asks for C++, so it's next."},
]

START, END = "<!-- projects:start -->", "<!-- projects:end -->"


def card(p, current=False):
    e = html.escape
    cur = ' aria-current="page"' if current else ""
    return (f'<li><a class="pcard" href="{p["href"]}"{cur}>'
            f'<img src="/art/{p["slug"]}.png" alt="" width="128" height="80">'
            f'<span class="pname">{e(p["name"])}</span>'
            f'<span class="gem {p["gem"][0]}">{e(p["gem"][1])}</span>'
            f'<span class="pline">{e(p["line"])}</span></a></li>')


def row(items):
    return '<ul class="projects">\n        ' + "\n        ".join(items) + "\n      </ul>"


def block_for(page: Path) -> str:
    rel = "/" + page.relative_to(ROOT).as_posix()
    if rel == "/index.html":
        return row([card(p) for p in PROJECTS])
    others = [card(p) for p in PROJECTS if p["href"] != rel]
    return ('<section class="more" aria-labelledby="more-title">\n      <div class="head">'
            '<h2 id="more-title">Choose another project</h2>'
            '<a class="btn ghost" href="/">Back to home</a></div>\n      ' + row(others) + "\n    </section>")


def main(check: bool) -> int:
    stale = []
    # Version tag from the stylesheet's content: a changed design gets a new URL, so no browser keeps the old one.
    css_v = hashlib.sha256((ROOT / "styles.css").read_bytes()).hexdigest()[:10]
    for page in [*sorted(ROOT.glob("*.html")), *sorted((ROOT / "projects").glob("*.html"))]:
        text = page.read_text()
        new = re.sub(r'href="/styles\.css(\?v=[0-9a-f]+)?"', f'href="/styles.css?v={css_v}"', text)
        if START in new:
            a, b = new.index(START) + len(START), new.index(END)
            new = new[:a] + "\n      " + block_for(page) + "\n      " + new[b:]
        if new != text:
            stale.append(page.name)
            if not check:
                page.write_text(new)
    if check and stale:
        print("Out of date, run scripts/build_cards.py:", ", ".join(stale))
        return 1
    print("cards", "ok" if check else f"written ({len(stale)} changed)")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))
