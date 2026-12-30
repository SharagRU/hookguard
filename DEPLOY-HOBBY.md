# HookGuard — Vercel Hobby deployment patch

This ZIP is an **overlay**, not a complete copy of the repository. Extract it into
the root of your existing `hookguard` repository and allow files to be replaced.
It adds the Vercel entrypoint and cron route, switches hosted storage to Neon
Postgres, and keeps SQLite for local development.

## 1. Apply the patch on the deployment branch

Open PowerShell in your local repository:

```powershell
git switch vercel-hobby-deploy
```

Extract this ZIP into that repository folder. Then:

```powershell
git status
git add .
git commit -m "Prepare HookGuard for Vercel Hobby"
git push -u origin vercel-hobby-deploy
```

Do not apply this patch to `main`.

## 2. Vercel project settings

In the Vercel project connected to `hookguard`:
- Set the Git production branch to `main` for now.
- Deploy `vercel-hobby-deploy` as a Preview branch first.
- Keep the Neon integration connected to the same Vercel project.
- Confirm the Neon integration created `DATABASE_URL` for Production and Preview.
  The application reads `DATABASE_URL`; it does not need `DATABASE_URL_UNPOOLED`.

Add these variables for **Preview** and **Production**:
- `HOOKGUARD_SECRET` — a new long random HMAC secret.
- `CRON_SECRET` — a different long random value for the cron endpoint.
- `HOOKGUARD_MAX_ATTEMPTS` = `4`
- `HOOKGUARD_BASE_BACKOFF` = `2`
- `HOOKGUARD_MAX_BACKOFF` = `60`
- `HOOKGUARD_TIMESTAMP_TOLERANCE` = `300`
- `HOOKGUARD_WORKER_ENABLED` = `false`

Use Vercel's generated Neon `DATABASE_URL`. Do not paste database passwords into GitHub or commit them to files. If you previously exposed a database URL or webhook secret, rotate it in the provider dashboard.

## 3. Deploy and smoke-test

After pushing, wait for the Vercel Preview deployment to finish.

Open:
- `https://YOUR-PREVIEW-DOMAIN/health` — should return `status: ok` and `database: postgres`.
- `https://YOUR-PREVIEW-DOMAIN/` — dashboard.
- `https://YOUR-PREVIEW-DOMAIN/docs` — API docs.

The Hobby cron schedule is every 15 minutes, so retry processing is not second-precise. First delivery and manual replay are attempted during their API invocation; later retry attempts are processed by the cron route in small batches.

## 4. Important deployment limitations

- Vercel serverless functions cannot host the original always-running worker. This patch disables it on Vercel and uses Vercel Cron for later retry attempts.
- Neon Postgres is used on Vercel because function filesystems are ephemeral. Local development continues using SQLite.
- Hosted custom `X-HookGuard-Target` URLs are rejected to avoid exposing an arbitrary outbound-request proxy. The built-in mock receiver remains the hosted demo target.
- This remains a portfolio demo. Dashboard and operator APIs are not authenticated; do not send real customer data or production webhook traffic to it.
- Vercel Hobby cron timing has a scheduling window; it is unsuitable for precise retry SLAs.

## 5. If deployment fails

Check Vercel → Deployments → failed deployment → Build Logs. Check that the Neon integration's `DATABASE_URL` is present in the same environment as the Preview deployment. Never share a screenshot that reveals environment-variable values.
