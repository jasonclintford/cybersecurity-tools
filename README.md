# Cybersecurity Tools Atlas

This project generates a GitHub Pages documentation site containing a large, categorized cybersecurity tooling atlas with improved writing depth and multi-level navigation.

## Generated Site

- Entry page: `docs/index.html`
- Open-source hub: `docs/open-source/index.html`
- Commercial hub: `docs/commercial/index.html`
- AI-powered hub: `docs/ai-powered/index.html`
- Open-source full catalog: `docs/open-source-catalog.html`
- Commercial full catalog: `docs/commercial-catalog.html`
- AI-powered full catalog: `docs/ai-powered-catalog.html`
- Methodology: `docs/methodology.html`

## Current Build Stats

- Open-source tools: 4350
- Commercial tools: 186
- AI-powered tools: 48
- Total words across docs: 1357887
- Generation detail level: 1
- Open-source hub/category words: 645234
- Commercial hub/category words: 30419
- AI hub/category words: 8324

## Regenerate (with local virtual environment)

```bash
python3 -m venv .venv
.venv/bin/pip install markdown requests
.venv/bin/python scripts/generate_docs.py --min-words 100000
```

## Publish on GitHub Pages

1. Push this project to a GitHub repository.
2. In GitHub, open **Settings > Pages**.
3. Set **Source** to `Deploy from a branch`.
4. Select branch `main` (or your default branch) and folder `/docs`.
5. Save. GitHub will publish the site using `docs/index.html`.
