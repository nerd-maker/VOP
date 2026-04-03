# Vercel Frontend Deployment Checklist

Use this checklist when deploying the Next.js frontend in [C:\Users\Utkarsh\Desktop\VOP\frontend](C:\Users\Utkarsh\Desktop\VOP\frontend) to Vercel while the backend runs on Render.

## 1. Pre-flight

- Confirm the Render API is live first.
- Confirm the Render API health check works:

```bash
curl https://<your-render-api-domain>/health
```

- Use the Render root URL only in Vercel. Do not append `/api/v1` because the frontend client already appends it in [api.ts](C:\Users\Utkarsh\Desktop\VOP\frontend\lib\api.ts).

## 2. Create the Vercel project

- Import the GitHub repository into Vercel.
- Set `Root Directory` to `frontend`.
- Keep the framework preset as `Next.js`.
- Use the default install command: `npm install`.
- Use the default build command: `npm run build`.

## 3. Production environment variables

Set these in the Vercel dashboard before the first production deploy:

```env
NEXT_PUBLIC_API_URL=https://<your-render-api-domain>
NEXT_PUBLIC_REGCHECK_ENABLED=false
```

Turn `NEXT_PUBLIC_REGCHECK_ENABLED` to `true` only after the backend has a working `REGCHECK_API_URL` and `REGCHECK_API_KEY`.

## 4. Backend CORS

In Render, set the API service `CORS_ORIGINS` env var to include:

```env
https://<your-vercel-production-domain>,https://<any-custom-frontend-domain>,http://localhost:3000,http://127.0.0.1:3000
```

This is required because the API now reads its CORS allowlist from `CORS_ORIGINS`.

## 5. First production deploy

- Trigger the first deploy from the Vercel dashboard.
- After deploy, open the production URL and verify:
  - login/register page works
  - project dashboard loads
  - population profiles load
  - report history page loads without console/network errors

## 6. Post-deploy smoke checks

From the browser and network tab, confirm these requests succeed:

- `GET https://<your-render-api-domain>/health`
- `POST https://<your-render-api-domain>/api/v1/auth/login`
- `GET https://<your-render-api-domain>/api/v1/projects/`
- `GET https://<your-render-api-domain>/api/v1/population/profiles`

## 7. Common mistakes to avoid

- Do not set `NEXT_PUBLIC_API_URL` to `https://<domain>/api/v1`.
- Do not leave the backend CORS list on the placeholder domain.
- Do not enable RegCheck in the frontend before the backend bridge credentials are configured.
- Do not deploy the frontend from the repo root; the correct root is `frontend`.

## 8. Useful rollback path

- If a bad deploy goes out, use Vercel Deployment History and promote the last healthy deployment.
- If the frontend is healthy but API calls fail, fix Render env/CORS first; the frontend usually does not need a rebuild unless `NEXT_PUBLIC_API_URL` changes.
