# Onboarding

## What the app does

It finds up to three truck routes between two places and rates the weather the truck will meet along each one, at the time it gets there. It recommends a route and shows the routes, checkpoints and forecast on a map.

## Required versions

| Tool | Version | Check |
|---|---|---|
| Python | 3.13 | `python3.13 --version` |
| Node.js | 24.15 or newer (22.22.2 or newer on the 22 line) | `node --version` |
| npm | Comes with Node.js | `npm --version` |
| Git | Any recent version | `git --version` |

With nvm, run `nvm install` inside `frontend/` to get the version in `frontend/.nvmrc`.

No database or API keys are needed. You do need an internet connection, because routes, weather, place search and map tiles come from public services.

Get the code:

```bash
git clone https://github.com/Hamxa003/spotter.git
cd spotter
```

## Backend setup

From the repository root:

```bash
cd backend
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
python manage.py runserver
```

On Windows, activate with `.venv\Scripts\activate`.

The API is now at http://127.0.0.1:8000. Check it in another terminal:

```bash
curl http://127.0.0.1:8000/api/health
```

It should print `{"status":"ok"}`. There are no migrations to run.

## Frontend setup

In a second terminal, from the repository root:

```bash
cd frontend
npm ci
cp .env.example .env
npm run dev
```

Open http://localhost:5173. The development server passes `/api` requests to the backend.

## A first trip

The form is filled in with Dallas to Atlanta, leaving at 8:00 tomorrow, with a 42,000 lb load and a checkpoint every 25 miles. Press **Plan trip**.

Within about a minute you should see:

- Usually three routes on the map, each with a card showing its time, distance and miles at each risk level. One is labelled **Recommended**, or **Least risky** under a "Do not depart" warning if every route has No Travel weather.
- A sentence explaining the choice.
- The selected route coloured by risk, with a dot at each checkpoint. Click a dot for the weather there.
- A panel over the map with **Trip risk**, **Wind**, **Rain** and **Snow**, a slider and a play button.

Choose **Wind**, tick **Area shading** and drag the slider. The shading around the routes and the colours of the selected route follow the hour you pick, and the truck marker moves along the route.

Real weather decides the colours, so a calm day is green everywhere. The number of routes depends on the routing service.

## Tests and lint

Backend, with the virtual environment active, from `backend/`:

```bash
pytest
ruff check .
ruff format --check .
```

Frontend, from `frontend/`:

```bash
npm test
npm run lint
npm run build
```

The tests use saved responses and do not call the public services.

## Environment variables

Backend, in `backend/.env`. The defaults apply when a variable is not set; `.env.example` sets the values for local work.

| Variable | Purpose | Default |
|---|---|---|
| `DEBUG` | `True` turns on Django debug pages. | Off (`.env.example` sets `True`) |
| `SECRET_KEY` | Django's signing key. | A random key on each start |
| `ALLOWED_HOSTS` | Comma separated host names the API answers to. | `localhost,127.0.0.1` |
| `VALHALLA_URL` | Truck routing service. | `https://valhalla1.openstreetmap.de` |
| `OSRM_URL` | Fallback routing service. | `https://router.project-osrm.org` |
| `OPEN_METEO_URL` | Weather forecast service. | `https://api.open-meteo.com` |
| `PHOTON_URL` | Place search service. | `https://photon.komoot.io` |

Frontend, in `frontend/.env`:

| Variable | Purpose | Default |
|---|---|---|
| `API_PROXY_TARGET` | Where the development server sends `/api` requests. It has no effect on a production build. | `http://127.0.0.1:8000` |

## Where things are

| Looking for | File |
|---|---|
| Risk thresholds and load rules | `backend/routing/services/risk.py` |
| Route ranking and the reason sentence | `backend/routing/services/recommend.py` |
| Checkpoint spacing and arrival times | `backend/routing/services/checkpoints.py` |
| Choosing three routes and falling back to OSRM | `backend/routing/services/routes.py` |
| Weather batching, caching and time matching | `backend/routing/services/weather.py` |
| Points for the area shading | `backend/routing/services/corridor.py` |
| The steps of one trip plan | `backend/routing/services/planner.py` |
| Calls to outside services | `backend/routing/clients/` |
| Input validation and response shape | `backend/routing/serializers.py` |
| Error messages | `backend/routing/errors.py` |
| Page layout and data loading | `frontend/src/App.tsx` |
| Form, route cards, slider panel | `frontend/src/components/` |
| Map and its layers | `frontend/src/map/` |
| Route colouring, shading and truck position | `frontend/src/lib/` |
| Backend tests | `backend/tests/` |
| Frontend tests | next to the code, as `*.test.ts` and `*.test.tsx` |

The API has four endpoints: `GET /api/health`, `GET /api/geocode?q=`, `POST /api/trips/plan` and `POST /api/heatmap`.

## Deployment

The app runs as one Vercel project with two services, described in `vercel.json`: the Vite frontend and the Django API. Requests to `/api/` go to the API and everything else to the frontend, so both share one address.

1. Import the repository in Vercel and keep the repository root as the project root.
2. In the project's build settings, set the framework preset to **Services**.
3. Add these environment variables:
   - `SECRET_KEY`: a long random string.
   - `ALLOWED_HOSTS`: the host name of the deployment, such as `your-project.vercel.app`, without `https://`.
   - Leave `DEBUG` unset.
4. Deploy. Later pushes to `main` deploy again when the repository is connected.
5. Open `https://your-project.vercel.app/api/health`, then plan a trip.

The Python version comes from `backend/.python-version` and the Node.js range from `frontend/package.json`.

## Common problems

**Port already in use.** Find the process with `lsof -i :8000` or `lsof -i :5173` and stop it. To run the backend on another port, use `python manage.py runserver 8001` and set `API_PROXY_TARGET=http://127.0.0.1:8001` in `frontend/.env`, then restart the frontend. The frontend picks the next free port by itself and prints the address.

**Wrong Python version.** Errors while installing usually mean the virtual environment was made with an older Python, often the system `python3`. Delete `backend/.venv` and create it again with `python3.13`.

**Wrong Node.js version.** `EBADENGINE` warnings from `npm ci`, "Cannot find native binding", or tests failing to start mean Node.js is too old. Check `node --version`, switch versions, delete `frontend/node_modules` and run `npm ci` again.

**"The server cannot be reached".** The backend is not running, or `API_PROXY_TARGET` points to the wrong port.

**Provider limits.** The public services are shared and rate limited. "A map or weather service is not responding" means one of them refused or timed out; wait a minute and try again. The backend log names the service and the reason. Open-Meteo also has a daily limit for each IP address, which shared hosting can reach on behalf of other users.

**CORS errors.** The API sends no CORS headers because the browser only ever calls the address that served the page. Use the frontend's address and relative `/api` paths. If you host the frontend and API separately, you need to add a proxy or CORS support.
