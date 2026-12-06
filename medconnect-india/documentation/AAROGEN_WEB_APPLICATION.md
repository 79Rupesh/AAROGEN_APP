# AAROGEN web application

Run:

```powershell
cd frontend
npm install
npm run dev -- -H 0.0.0.0
```

Set `API_INTERNAL_URL` in `frontend/.env.local` to the server-side FastAPI target. Browser calls use same-origin `/api/v1`; the target is not exposed to the client.

The approved icon is used in layout metadata, PWA manifest, header, login, and footer.
