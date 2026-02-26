# Cybersecurity Tools Atlas

This project generates a GitHub Pages documentation site containing a large, categorized catalog of cybersecurity tools.

## Generated Site

- Entry page: `docs/index.html`
- Open-source catalog: `docs/open-source-catalog.html`
- Commercial catalog: `docs/commercial-catalog.html`
- AI-powered catalog: `docs/ai-powered-catalog.html`
- Methodology: `docs/methodology.html`

## Current Build Stats

- Open-source tools: 4350
- Commercial tools: 186
- AI-powered tools: 48
- Total words across docs: 369898
- Generation detail level: 1

## Regenerate

```bash
.venv/bin/python scripts/generate_docs.py --min-words 100000
```

## Publish on GitHub Pages

1. Push this project to a GitHub repository.
2. In GitHub, open **Settings > Pages**.
3. Set **Source** to `Deploy from a branch`.
4. Select branch `main` (or your default branch) and folder `/docs`.
5. Save. GitHub will publish the site using `docs/index.html`.
