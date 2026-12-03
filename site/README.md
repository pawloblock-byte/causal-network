# Site

Static, dependency-free documentation site for Causal Network. No CDN, no web fonts, no
analytics, no JavaScript framework; the only script is a ~2 KB offline search.

## Structure

```
site/
  index.html, architecture.html, economics.html,
  roadmap.html, participate.html, faq.html   hand-written overview pages
  docs/                                      generated library (26 documents)
    whitepaper.html  constitution.html
    specs/          S-00 … S-13
    guides/         getting started, user, operator, developer, glossary, faq
    security.html  contributing.html  code-of-conduct.html  changelog.html
    index.html     search.html  search-index.json
  assets/          style.css, docs.css, search.js
  sitemap.xml, robots.txt, 404.html
```

## Rebuild

The library under `docs/` is generated from the repository Markdown, so it cannot drift
from the specifications:

```bash
pip install -r tools/requirements-site.txt
python3 tools/build_site.py            # regenerate site/docs/
python3 tools/build_site.py --base-url https://example.org/
```

CI rebuilds and fails if `site/` differs from what the Markdown produces.

## Preview

```bash
python3 -m http.server 8000 --directory site
```

Then open <http://localhost:8000/>. Opening `index.html` directly also works, except the
search page, which needs HTTP to fetch its index.

## Deploy

`.github/workflows/pages.yml` publishes `site/` to GitHub Pages on every push to `main`:
https://pawloblock-byte.github.io/causal-network/
