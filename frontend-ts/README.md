# React + TypeScript UI

The Docker build compiles and serves the UI. For development, run `python -m uvicorn api.main:app --port 8000` from the repository root in a configured Python environment. In frontend-ts run `npm ci` followed by `npm run dev`. Vite proxies /api to the backend. Use `npm run build` to check TypeScript and produce dist/.
