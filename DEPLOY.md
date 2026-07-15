# Deploying Ledgerline to a live URL

I can't provision a hosting account or deploy this myself from here — this sandbox
only has network access to package registries (PyPI, npm, GitHub), not to
Render/Railway/Fly's APIs, and it can't hold your login credentials. But the app
is already configured to deploy in about 5 minutes on any of these. Free tiers
work fine for demoing to prospects.

## Option A — Render (easiest, has a free tier)
1. Push this folder to a GitHub repo (private is fine)
2. render.com → New → Web Service → connect the repo
3. Render reads `render.yaml` automatically and asks you to fill in the env vars
   from `.env.example` in its dashboard (no `.env` file needed in production)
4. Deploy — you get a URL like `ledgerline.onrender.com`

## Option B — Railway
1. Push to GitHub, railway.app → New Project → Deploy from repo
2. Railway auto-detects the `Procfile`
3. Add the same env vars from `.env.example` in Railway's Variables tab
4. Deploy — you get a URL like `ledgerline.up.railway.app`

## Option C — Fly.io
Same idea: `fly launch` in this folder, it detects the Procfile, add secrets with
`fly secrets set SMTP_HOST=... SMTP_USER=...` etc., `fly deploy`.

## Custom domain
All three let you point a subdomain (e.g. `invoices.yourcompany.com`) at the
deployed app once it's live — worth doing before showing it to a paying client.

## One thing to change for multi-tenant use
Right now one deployment = one `.env` = one brand. If you want a *single* running
app to serve multiple white-label clients at different subdomains instead of a
separate deploy per client, that's a bigger change (per-tenant config lookup by
domain) — say the word and I'll build that version next.
