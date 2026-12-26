# CRISISIQ (AEGIS-OPT)
Simulated emergency resource allocation. Needs Node.js 20+ and Python 3.11+.
Run `install.bat`, then `start.bat`, then open http://localhost:3000.
Tests (after install): `.venv\Scripts\python -m unittest discover tests`

## Demo
Dispatch TR-1, Run live, block B-E, try a what-if, override, undo, SITREP, reset.

## Deploy
1. Create an empty GitHub repo, then: `git init; git add .; git commit -m init; git branch -M main; git remote add origin URL; git push -u origin main`
2. Render, New Web Service: build `pip install -r requirements.txt`, start `uvicorn main:app --app-dir backend --host 0.0.0.0 --port $PORT`, one instance.
3. Vercel, import repo: root directory `frontend`, variable `NEXT_PUBLIC_API_URL` = Render URL (no trailing slash).
4. On Render set `CORS_ORIGINS` = Vercel URL (no trailing slash), redeploy.
5. Check RENDER_URL/api/state, then the Vercel site.

## Limits
Synthetic data; one shared in-memory simulation (lost on restart); no login. Drones fly straight; ground units move one road node per step.
