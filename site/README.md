# Causal Network site

This directory is the static site for Causal Network v1.0.0: six HTML pages and one shared
stylesheet. Preview it with `python3 -m http.server 8000` run from `site/`, then open
`http://localhost:8000/` (or open `index.html` directly in a browser); the site itself needs no build
step and no server-side code. Run the server from the repository root instead
(`python3 -m http.server 8000` then open `/site/`) if you also want the `../CONSTITUTION.md`,
`../specs/` and `../whitepaper/` links to resolve, because a server rooted at `site/` cannot serve
files above it.

**No external resources, ever.** Every page must work with the network switched off: no CDN, no web
fonts, no analytics, no remote images, no iframes, no fetches, and no third-party scripts. All
visuals are inline SVG or CSS, and typography uses system font stacks only. Any change that adds a
remote request is a bug in this directory, however convenient it looks.
