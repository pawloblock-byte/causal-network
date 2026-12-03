#!/usr/bin/env python3
"""Static site generator for the Causal Network documentation library.

Reads the normative Markdown in the repository and emits a self-contained
multi-page site under ``site/`` with a shared header, sidebar, breadcrumbs,
prev/next navigation, a client-side search page and a sitemap.

No external requests, no CDN, no JavaScript framework: the generated pages work
offline and from a local file system.

Usage:
    python3 tools/build_site.py [--base-url https://example.org/]
"""

from __future__ import annotations

import html
import json
import os
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"

DEFAULT_BASE_URL = "https://pawloblock-byte.github.io/causal-network/"

FAVICON = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E"
    "%3Ccircle cx='12' cy='12' r='10' fill='%230b0f14'/%3E%3Cg fill='%237fe0d2'%3E"
    "%3Ccircle cx='8' cy='15' r='1.7'/%3E%3Ccircle cx='12' cy='8' r='2'/%3E"
    "%3Ccircle cx='16' cy='15' r='1.5'/%3E%3C/g%3E%3C/svg%3E"
)

NAV = [
    ("index.html", "Overview"),
    ("architecture.html", "Architecture"),
    ("economics.html", "Economics"),
    ("roadmap.html", "Roadmap"),
    ("participate.html", "Participate"),
    ("faq.html", "FAQ"),
    ("docs/index.html", "Library"),
]

PORTAL_PAGES = {"index", "architecture", "economics", "roadmap", "participate", "faq"}


@dataclass
class Page:
    source: Path
    out: Path            # relative to SITE
    title: str
    section: str
    description: str = ""

    @property
    def slug(self) -> str:
        return self.out.name


# ---------------------------------------------------------------------------
# page inventory
# ---------------------------------------------------------------------------

SPEC_TITLES = {
    "00-CONSTANTS": "S-00 — Canonical constants",
    "01-kernel": "S-01 — The causal kernel",
    "02-identity": "S-02 — Causal identity",
    "03-consensus": "S-03 — Causal consensus",
    "04-proof-gated-evolution": "S-04 — Proof-gated evolution",
    "05-cstp": "S-05 — Substrate transition (CSTP)",
    "06-security": "S-06 — Security model",
    "07-economics": "S-07 — Economics",
    "08-time": "S-08 — Causal time",
    "09-rights": "S-09 — Rights and privacy",
    "10-access": "S-10 — Universal access",
    "11-survival-benchmark": "S-11 — Survival benchmarks",
    "12-independence-index": "S-12 — Independence index",
    "13-cli-reference": "S-13 — CLI contract",
}

GUIDE_TITLES = {
    "GETTING-STARTED": "Getting started",
    "USER-GUIDE": "User guide",
    "OPERATOR-GUIDE": "Operator guide",
    "DEVELOPER-GUIDE": "Developer guide",
    "GLOSSARY": "Glossary",
    "FAQ": "Questions and answers",
}

GUIDE_ORDER = ["GETTING-STARTED", "USER-GUIDE", "OPERATOR-GUIDE", "DEVELOPER-GUIDE", "GLOSSARY", "FAQ"]


def spec_slug(name: str) -> str:
    num, _, rest = name.partition("-")
    return f"{num}-{rest.lower()}"


def build_inventory() -> list[Page]:
    pages: list[Page] = []

    pages.append(
        Page(
            ROOT / "whitepaper" / "CAUSAL-NETWORK-WHITEPAPER-v1.0.md",
            Path("docs/whitepaper.html"),
            "Whitepaper v1.0",
            "Library",
            "The full technical paper: architecture, kernel, consensus, proof gate, economics, roadmap.",
        )
    )
    pages.append(
        Page(
            ROOT / "CONSTITUTION.md",
            Path("docs/constitution.html"),
            "Constitution",
            "Library",
            "Nine articles, each with a predicate, a test and an explicit non-claim.",
        )
    )

    for name, title in SPEC_TITLES.items():
        src = ROOT / "specs" / f"{name}.md"
        if src.exists():
            pages.append(Page(src, Path("docs/specs") / f"{spec_slug(name)}.html", title, "Specification"))

    for name in GUIDE_ORDER:
        src = ROOT / "docs" / "guides" / f"{name}.md"
        if src.exists():
            pages.append(
                Page(src, Path("docs/guides") / f"{name.lower().replace('_', '-')}.html", GUIDE_TITLES[name], "Guides")
            )

    project = [
        ("SECURITY.md", "Security policy", "How to report a vulnerability, and what v1.0 does not protect."),
        ("CONTRIBUTING.md", "Contributing", "How to propose changes without breaking the constitution."),
        ("CODE_OF_CONDUCT.md", "Code of conduct", "Expected behaviour in issues, pull requests and discussions."),
        ("CHANGELOG.md", "Changelog", "What shipped in v1.0.0 and what is still missing."),
    ]
    for filename, title, desc in project:
        src = ROOT / filename
        if src.exists():
            pages.append(Page(src, Path("docs") / (filename.split(".")[0].lower().replace("_", "-") + ".html"),
                              title, "Project", desc))

    return pages


# ---------------------------------------------------------------------------
# markdown rendering
# ---------------------------------------------------------------------------

MD = markdown.Markdown(
    extensions=["tables", "fenced_code", "toc", "sane_lists", "attr_list"],
    extension_configs={"toc": {"permalink": False, "toc_depth": "2-3"}},
)


def _repo_path(source: Path, href: str) -> Path | None:
    clean = href.split("#", 1)[0].split("?", 1)[0]
    if not clean or clean.startswith(("http://", "https://", "mailto:", "data:", "#")):
        return None
    if not clean.endswith((".md", ".MD")) and not clean.endswith("LICENSE"):
        return None
    candidate = (source.parent / clean).resolve()
    try:
        return candidate.relative_to(ROOT)
    except ValueError:
        return None


def url_map(pages: list[Page]) -> dict[str, Path]:
    mapping: dict[str, Path] = {}
    for page in pages:
        mapping[str(page.source.relative_to(ROOT))] = page.out
    mapping["README.md"] = Path("index.html")
    mapping["LICENSE"] = Path("LICENSE.html")
    mapping["site/index.html"] = Path("index.html")
    for portal in PORTAL_PAGES:
        mapping[f"site/{portal}.html"] = Path(f"{portal}.html")
    return mapping


def rewrite_links(text: str, source: Path, out: Path, mapping: dict[str, Path]) -> str:
    def repl(match: re.Match) -> str:
        href = match.group(1)
        target = _repo_path(source, href)
        if target is None:
            return match.group(0)
        key = str(target).replace(os.sep, "/")
        dest = mapping.get(key)
        if dest is None:
            return match.group(0)
        anchor = ""
        if "#" in href:
            anchor = "#" + href.split("#", 1)[1]
        rel = os.path.relpath(SITE / dest, start=(SITE / out).parent)
        return f'href="{rel.replace(os.sep, "/")}{anchor}"'

    return re.sub(r'href="([^"]+)"', repl, text)


def render(page: Page, mapping: dict[str, Path]) -> tuple[str, str, str]:
    raw = page.source.read_text(encoding="utf-8")
    body = MD.convert(raw)
    toc = MD.toc
    MD.reset()
    body = rewrite_links(body, page.source, page.out, mapping)
    body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    body = body.replace("<pre>", '<div class="code-wrap"><pre>').replace("</pre>", "</pre></div>")
    return body, toc, raw


# ---------------------------------------------------------------------------
# templates
# ---------------------------------------------------------------------------


def depth(path: Path) -> str:
    return "../" * (len(path.parents) - 0 if path.parent != Path(".") else 0) if path.parent != Path(".") else ""


def rel_prefix(out: Path) -> str:
    parts = out.parent.parts
    return "../" * len(parts) if parts else ""


def header(out: Path, title: str) -> str:
    prefix = rel_prefix(out)
    items = []
    for href, label in NAV:
        current = ""
        target = href
        if href.startswith("docs/"):
            if out.parts and out.parts[0] == "docs":
                current = ' aria-current="page"'
        elif Path(href).stem == "index":
            if not out.parts or out.parts[0] != "docs":
                if out.name == "index.html":
                    current = ' aria-current="page"'
        elif Path(href).stem == out.stem and out.parent == Path("."):
            current = ' aria-current="page"'
        items.append(f'<li><a href="{prefix}{target}"{current}>{label}</a></li>')
    nav = "\n".join(items)
    return f"""<a class="skip-link" href="#main">Skip to main content</a>

<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="{prefix}index.html">
      <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <g stroke="currentColor" stroke-width="1.3" fill="none" opacity="0.6">
          <path d="M5 18 L10 7 M10 7 L15 12 M15 12 L20 6 M15 12 L18 19 M5 18 L15 12"></path>
        </g>
        <g fill="currentColor">
          <circle cx="5" cy="18" r="1.8"></circle>
          <circle cx="10" cy="7" r="1.8"></circle>
          <circle cx="15" cy="12" r="2.1"></circle>
          <circle cx="20" cy="6" r="1.6"></circle>
          <circle cx="18" cy="19" r="1.6"></circle>
        </g>
      </svg>
      <span>Causal Network</span>
      <span class="version">v1.0.0</span>
    </a>
    <nav class="nav" aria-label="Primary">
      <ul>
{nav}
      </ul>
    </nav>
  </div>
</header>
"""


def footer(out: Path) -> str:
    prefix = rel_prefix(out)
    links = "\n".join(f'        <li><a href="{prefix}{href}">{label}</a></li>' for href, label in NAV)
    return f"""<footer class="site-footer">
  <div class="wrap">
    <p>Causal Network v1.0.0. A reference implementation and a normative specification. Not deployed,
      not audited, not an investment. No price claim is made.</p>
    <p>The normative text is the repository: <a href="{prefix}docs/constitution.html">CONSTITUTION.md</a>,
      <a href="{prefix}docs/specs/00-constants.html">specs/00-CONSTANTS.md</a>. Where this site and the
      repository disagree, the repository wins.</p>
    <ul class="footer-links">
{links}
    </ul>
  </div>
</footer>
"""


def sidebar(page: Page, pages: list[Page]) -> str:
    prefix = rel_prefix(page.out)
    groups: dict[str, list[Page]] = {}
    for item in pages:
        groups.setdefault(item.section, []).append(item)
    order = ["Library", "Specification", "Guides", "Project"]
    out = ['<form class="docs-search" action="{p}docs/search.html" method="get" role="search">'
           '<label class="visually-hidden" for="q">Search the library</label>'
           '<input id="q" name="q" type="search" placeholder="Search the library" autocomplete="off">'
           '<button type="submit">Search</button></form>'.format(p=prefix)]
    for section in order:
        if section not in groups:
            continue
        items = sorted(groups[section], key=lambda x: x.out.as_posix())
        if section == "Specification":
            items = sorted(groups[section], key=lambda x: x.out.name)
        if section == "Guides":
            items = sorted(groups[section], key=lambda x: GUIDE_ORDER.index(next(
                (g for g in GUIDE_ORDER if g.lower().replace("_", "-") in x.out.name), GUIDE_ORDER[0])))
        out.append(f'<p class="docs-group">{section}</p><ul class="docs-list">')
        for item in items:
            rel = os.path.relpath(SITE / item.out, start=(SITE / page.out).parent).replace(os.sep, "/")
            current = ' aria-current="page"' if item.out == page.out else ""
            out.append(f'  <li><a href="{rel}"{current}>{html.escape(item.title)}</a></li>')
        out.append("</ul>")
    return "\n".join(out)


def breadcrumb(page: Page) -> str:
    prefix = rel_prefix(page.out)
    trail = [f'<a href="{prefix}index.html">Overview</a>', f'<a href="{prefix}docs/index.html">Library</a>']
    if page.section == "Specification":
        trail.append(f'<a href="{prefix}docs/index.html#specification">Specification</a>')
    elif page.section == "Guides":
        trail.append(f'<a href="{prefix}docs/index.html#guides">Guides</a>')
    elif page.section == "Project":
        trail.append(f'<a href="{prefix}docs/index.html#project">Project</a>')
    trail.append(f"<span>{html.escape(page.title)}</span>")
    return '<nav class="crumbs" aria-label="Breadcrumb">' + " / ".join(trail) + "</nav>"


def prev_next(page: Page, pages: list[Page]) -> str:
    same = [p for p in pages if p.section == page.section]
    if page.section == "Specification":
        same = sorted(same, key=lambda x: x.out.name)
    try:
        idx = same.index(page)
    except ValueError:
        return ""
    parts = ['<nav class="prev-next" aria-label="Section navigation">']
    if idx > 0:
        prev = same[idx - 1]
        rel = os.path.relpath(SITE / prev.out, start=(SITE / page.out).parent).replace(os.sep, "/")
        parts.append(f'<a class="prev" href="{rel}"><span>Previous</span>{html.escape(prev.title)}</a>')
    if idx + 1 < len(same):
        nxt = same[idx + 1]
        rel = os.path.relpath(SITE / nxt.out, start=(SITE / page.out).parent).replace(os.sep, "/")
        parts.append(f'<a class="next" href="{rel}"><span>Next</span>{html.escape(nxt.title)}</a>')
    parts.append("</nav>")
    return "\n".join(parts)


def page_shell(page: Page, pages: list[Page], body: str, toc: str) -> str:
    prefix = rel_prefix(page.out)
    source_url = (
        "https://github.com/pawloblock-byte/causal-network/blob/main/"
        + page.source.relative_to(ROOT).as_posix()
    )
    toc_block = f'<nav class="docs-toc" aria-label="On this page"><p class="docs-group">On this page</p>{toc}</nav>' if toc else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page.title)} — Causal Network</title>
<meta name="description" content="{html.escape(page.description or page.title)}">
<link rel="stylesheet" href="{prefix}assets/style.css">
<link rel="stylesheet" href="{prefix}assets/docs.css">
<link rel="icon" href="{FAVICON}">
</head>
<body>
{header(page.out, page.title)}
<div class="wrap docs-layout">
  <aside class="docs-sidebar">
    {sidebar(page, pages)}
  </aside>
  <main id="main" class="docs-main">
    {breadcrumb(page)}
    <article class="docs-article">
      <h1>{html.escape(page.title)}</h1>
{body}
    </article>
    <p class="docs-source">Source: <a href="{source_url}">{html.escape(page.source.relative_to(ROOT).as_posix())}</a> ·
      <a href="https://github.com/pawloblock-byte/causal-network">repository</a></p>
    {prev_next(page, pages)}
  </main>
</div>
{footer(page.out)}
</body>
</html>
"""


# ---------------------------------------------------------------------------
# library index, search, sitemap
# ---------------------------------------------------------------------------


def library_index(pages: list[Page]) -> str:
    cards = {
        "Library": ("Whitepaper, constitution", "The full argument and the rules that bind it."),
        "Specification": ("Normative specifications", "S-00 to S-13: constants, kernel, consensus, proof gate, economics."),
        "Guides": ("Practical guides", "Install, run, operate, develop — written to be followed."),
        "Project": ("Project policies", "Security, contribution, conduct, changelog."),
    }
    sections = []
    for section, (heading, blurb) in cards.items():
        items = [p for p in pages if p.section == section]
        if section == "Specification":
            items = sorted(items, key=lambda x: x.out.name)
        rows = "\n".join(
            f'<li><a href="{os.path.relpath(SITE / p.out, start=SITE / "docs").replace(os.sep, "/")}">'
            f"{html.escape(p.title)}</a></li>"
            for p in items
        )
        sections.append(
            f'<section class="docs-section" id="{section.lower()}">'
            f'<h2>{heading}</h2><p class="muted">{blurb}</p><ul class="link-list">{rows}</ul></section>'
        )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Library — Causal Network</title>
<meta name="description" content="Every document in the Causal Network repository: whitepaper, constitution, normative specifications, guides and policies.">
<link rel="stylesheet" href="../assets/style.css">
<link rel="stylesheet" href="../assets/docs.css">
<link rel="icon" href="{FAVICON}">
</head>
<body>
{header(Path("docs/index.html"), "Library")}
<main id="main" class="wrap docs-index">
  <p class="kicker">Library · v1.0.0</p>
  <h1>Everything, in reading order.</h1>
  <p class="lede">Four shelves: the argument, the rules, the instructions, the policies. Every document here
    is generated from the repository, so the site cannot drift from the specification without the build
    failing.</p>
  <form class="docs-search docs-search--wide" action="search.html" method="get" role="search">
    <label class="visually-hidden" for="q">Search the library</label>
    <input id="q" name="q" type="search" placeholder="Search specs, guides, whitepaper" autocomplete="off">
    <button type="submit">Search</button>
  </form>
  <div class="docs-grid">
  {"".join(sections)}
  </div>
</main>
{footer(Path("docs/index.html"))}
</body>
</html>
"""


def search_page(pages: list[Page]) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Search — Causal Network</title>
<meta name="description" content="Search the Causal Network library offline.">
<link rel="stylesheet" href="../assets/style.css">
<link rel="stylesheet" href="../assets/docs.css">
<link rel="icon" href="{FAVICON}">
</head>
<body>
{header(Path("docs/search.html"), "Search")}
<main id="main" class="wrap docs-main docs-search-page">
  <h1>Search</h1>
  <form class="docs-search docs-search--wide" action="search.html" method="get" role="search">
    <label class="visually-hidden" for="q">Search the library</label>
    <input id="q" name="q" type="search" placeholder="fee, quorum, CSTP, provenance…" autocomplete="off">
    <button type="submit">Search</button>
  </form>
  <p class="muted" id="search-status">Type a term. The index is a local file; no request leaves this page.</p>
  <ol class="search-results" id="results"></ol>
</main>
{footer(Path("docs/search.html"))}
<script src="../assets/search.js"></script>
</body>
</html>
"""


def not_found(base: str) -> str:
    """The 404 page must work at any depth, so it is self-contained."""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page not found — Causal Network</title>
<style>
  :root {{ color-scheme: dark; }}
  body {{ margin: 0; min-height: 100vh; display: grid; place-items: center;
         background: #0b0f14; color: #e6edf3;
         font: 16px/1.6 ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }}
  main {{ max-width: 46ch; padding: 32px; }}
  .kicker {{ letter-spacing: .14em; text-transform: uppercase; font-size: .72rem; color: #7fe0d2; }}
  h1 {{ font-size: 1.9rem; line-height: 1.2; margin: .3em 0 .6em; }}
  a {{ color: #7fe0d2; }}
  p {{ color: #b9c6d1; }}
</style>
</head>
<body>
<main>
  <p class="kicker">404</p>
  <h1>There is no rule for this page.</h1>
  <p>The address does not resolve. Start from the overview or the library:</p>
  <p><a href="{base}index.html">Overview</a> · <a href="{base}docs/index.html">Library</a> ·
     <a href="https://github.com/pawloblock-byte/causal-network">Repository</a></p>
</main>
</body>
</html>
"""


def sitemap(pages: list[Page], base: str) -> str:
    urls = ["index.html", "architecture.html", "economics.html", "roadmap.html",
            "participate.html", "faq.html", "docs/index.html", "docs/search.html"]
    urls += [p.out.as_posix() for p in pages]
    today = date.today().isoformat()
    body = "\n".join(
        f"  <url><loc>{base}{u}</loc><lastmod>{today}</lastmod><priority>0.7</priority></url>" for u in urls
    )
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{body}\n</urlset>\n")


def search_index(pages: list[Page]) -> list[dict]:
    index = []
    for page in pages:
        text = page.source.read_text(encoding="utf-8")
        text = re.sub(r"```.*?```", " ", text, flags=re.S)
        text = re.sub(r"[#>*_`|]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        rel = os.path.relpath(SITE / page.out, start=SITE / "docs").replace(os.sep, "/")
        index.append({"t": page.title, "u": rel, "s": page.section, "x": text[:6000]})
    return index


# ---------------------------------------------------------------------------


def main(argv: list[str]) -> int:
    base = DEFAULT_BASE_URL
    if "--base-url" in argv:
        base = argv[argv.index("--base-url") + 1]
    if not base.endswith("/"):
        base += "/"

    pages = build_inventory()
    mapping = url_map(pages)

    written = 0
    for page in pages:
        body, toc, _ = render(page, mapping)
        target = SITE / page.out
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page_shell(page, pages, body, toc), encoding="utf-8")
        written += 1

    (SITE / "docs").mkdir(parents=True, exist_ok=True)
    (SITE / "docs" / "index.html").write_text(library_index(pages), encoding="utf-8")
    (SITE / "docs" / "search.html").write_text(search_page(pages), encoding="utf-8")
    (SITE / "404.html").write_text(not_found(base), encoding="utf-8")
    (SITE / "sitemap.xml").write_text(sitemap(pages, base), encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n", encoding="utf-8")
    (SITE / "docs" / "search-index.json").write_text(
        json.dumps(search_index(pages), ensure_ascii=False), encoding="utf-8"
    )
    (SITE / ".nojekyll").write_text("", encoding="utf-8")

    print(f"generated {written} document pages + index, search, 404, sitemap, robots")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
