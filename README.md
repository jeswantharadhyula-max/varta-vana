# varta-vana

A static news dashboard for creating Instagram Reel prompts. It reads `news.json`,
which is refreshed every 30 minutes by `.github/workflows/update-news.yml`.

## Deploying to Vercel

- The site entry point is `index.html` at the repository root.
- `news.json` is a deploy-time snapshot. On Vercel the browser uses it when it is
  fresh (less than 90 minutes old); otherwise it falls back to the serverless
  endpoint `/api/rss?cat=ap|india|geo|tech`, which fetches Google News RSS directly.
- Public CORS proxies remain only as a last-resort browser fallback.
- `vercel.json` sets `Cache-Control` on `news.json` so CDN/browsers revalidate.

If the GitHub integration is connected, every bot commit to `news.json` triggers
a Vercel deployment (roughly 48 per day). That is fine on small projects, but if
you want to avoid it, disconnect Git deployments and let `/api/rss` serve live data.

## Local

Open `index.html` in a browser, or serve the folder locally:

```bash
python -m http.server 8000
```

Then visit http://localhost:8000.
