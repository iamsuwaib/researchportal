# ResearchPortal v6

A static website of open PhD and postdoc positions (including China postdocs), with paid application services.
No server, no database server and no monthly hosting bill: it is plain HTML that GitHub Pages hosts for free.

## What is in this folder

| Path | What it does |
|---|---|
| `config.json` | Site name, your domain, contact email, prices, payment links, AdSense and newsletter settings. **Edit this first.** |
| `data/positions.json` | Every listing. Expired ones move to the archive automatically. |
| `raw/` | Drop new listings here (JSON list). `update.py` merges them without duplicates. |
| `build.py` | Generates the full website into `site/`. |
| `update.py` | Merges `raw/*.json` into the database; `--check-links` retires listings whose official page is gone. |
| `assets/` | Design (CSS), interactivity (filters, live countdowns) and logo. |
| `.github/workflows/deploy.yml` | Rebuilds and publishes every day and after every new batch of positions. |
| `AUTOMATION.md` | Instructions for the daily research job that finds new positions. |

## See it on your computer

```
python build.py
cd site
python -m http.server 8000
```
Then open http://localhost:8000

## Publish it (one time, about 15 minutes)

1. Create a free GitHub account and a new repository, e.g. `researchportal`.
2. Upload everything in this folder (not `site/`) to the repository.
3. In the repository: Settings > Pages > Source: **GitHub Actions**.
4. Actions tab > "Build and publish site" > Run workflow. Your site appears at `https://<username>.github.io/researchportal/`.
5. Optional: buy a domain (about 10 EUR/year) and add it under Settings > Pages > Custom domain. Put the same address in `config.json` as `base_url`.

## Turn on the money

- **Payment links:** create a Stripe Payment Link (or Lemon Squeezy / Gumroad) for each service and paste it as `pay_link` in `config.json`. The button then becomes "Pay and start".
- **Order form:** create a free form at formspree.io and paste its URL as `order_form_action`. Without it the form opens the visitor's email app.
- **Newsletter:** create a free Buttondown or MailerLite list and paste its form URL as `newsletter_form_action`.
- **Ads:** after the site has real traffic and content, apply for Google AdSense and paste your `ca-pub-...` id as `adsense_client`. Ad slots appear automatically.
- **Google:** submit `https://your-domain/sitemap.xml` in Google Search Console. Every listing carries JobPosting data, so it can show up in Google's job search.

## Content rules (protects you legally)

Facts (institution, salary, deadline) are fine to republish. Sentences are not: every summary must be written in our own words, and every listing links the official page. Takedown requests: set `"hidden": true` on that listing.
