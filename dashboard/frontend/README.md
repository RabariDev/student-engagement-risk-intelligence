# The Dropout Signal -- Dashboard Frontend

React (Vite + TypeScript) frontend for the results dashboard. Fetches
live data from the FastAPI backend in `../backend` -- see the root
`README.md`'s "Dashboard" section for full run instructions.

```bash
npm install
npm run dev      # dev server on :5173, proxies /api to :8000
npm run build    # type-checks + production build to dist/
```

`vite.config.ts` proxies `/api` and `/health` to `http://127.0.0.1:8000`,
so the backend must be running for the dashboard to show data.

## Structure

- `src/api/` -- typed fetch client (`client.ts`) and response shapes (`types.ts`)
- `src/components/` -- one component per dashboard section
- `src/App.tsx` -- fetches all endpoints on load, renders the page
- `src/index.css` -- design tokens (light/dark) and all component styling
