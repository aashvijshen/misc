# Clubhouse Setup (`sparksnstrokes.com/clubhouse`)

Clubhouse is the owner-only Kanban board for storefront orders and inquiries, served strictly from `site/worker/clubhouse.js` (zero files inside `site/public/`, zero links from the public storefront).

Until the 3 Zero Trust secrets are uploaded, `/clubhouse` and `/api/clubhouse/*` fail closed with **`403 Forbidden`**.

## 1. Create the Cloudflare Zero Trust Access App
In your existing **Cloudflare Dashboard → Zero Trust → Access → Applications → Add an application → Self-hosted (Public DNS)**:
1. Add **both** paths inside the **same** application (so they share one `AUD` tag and login cookie):
   - Domain: `sparksnstrokes.com` | Path: `clubhouse`
   - Domain: `sparksnstrokes.com` | Path: `api/clubhouse`
   - *(Leave Subdomain blank and do **not** leave Path blank, or the public store would be locked!)*
2. **Policy:** 1 policy (`Allow`) → **Include → Emails** → your exact Cloudflare account email.
3. **Authentication → Identity:** select **`Cloudflare`** (same setup as your Pebbles app).
4. **Details:** name it `Storefront Clubhouse`, keep App Launcher visibility off, click **Create**.
5. Copy the **Application Audience (AUD) Tag** from the new app's overview page. *(Your **Team Domain** is the same `<yourteam>.cloudflareaccess.com` you already used.)*

## 2. Migrate D1, Add Secrets & Deploy (Windows PowerShell)
Inside `site/`:

```powershell
git pull
npm run db:migrate:remote
npx wrangler secret put OWNER_EMAIL            # exact Cloudflare account email
npx wrangler secret put CF_ACCESS_TEAM_DOMAIN  # <yourteam>.cloudflareaccess.com
npx wrangler secret put CF_ACCESS_AUD          # AUD tag from Step 1
npm run deploy
```

## 3. Verify
```powershell
# Locked for unauthenticated callers (expect 302 Access redirect, never 200)
curl.exe -s -D - -o NUL https://sparksnstrokes.com/clubhouse | Select-String "HTTP/|location"
curl.exe -s -D - -o NUL https://sparksnstrokes.com/api/clubhouse/overview | Select-String "HTTP/|location"

# /admin stays 404
curl.exe -s -D - -o NUL https://sparksnstrokes.com/admin | Select-String "HTTP/"

# Public catalog stays 200
curl.exe -s -D - -o NUL https://sparksnstrokes.com/api/catalog | Select-String "HTTP/"
```

Then open **`https://sparksnstrokes.com/clubhouse`** in your browser and sign in with Cloudflare.
