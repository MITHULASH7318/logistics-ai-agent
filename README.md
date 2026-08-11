# Logistics AI Agent

A multi-agent logistics system: route optimization, delay prediction, fleet
monitoring, and delivery assignment — built with free APIs and no paid infra.

## Honest scope (read this before you put it on your resume)

| Agent | Status | Data source |
|---|---|---|
| Route Optimization | **Fully live** | Real routing via OSRM (free, public) |
| Delay Prediction | **Fully live** | Trained ML model on **simulated** historical trip data + real live weather (Open-Meteo) |
| Fleet Monitoring | **Rule-based, simulated telemetry** | No real IoT/OBD hardware connected — payload shape matches what a real device would send |
| Delivery Assignment | **Live, greedy baseline** | Real haversine-distance nearest-driver algorithm on demo drivers/orders |
| Coordinator (AI dispatcher) | **Fully live, optional** | Real LLM call (Groq, Llama 3.3 70B, free tier) that reasons about each event and decides an action. Skipped automatically if you don't set `GROQ_API_KEY` — the rest of the system still runs fine without it. |

**This coordinator is the actual "AI agent" piece** — it's the only agent that
uses a large language model to reason, rather than a trained ML model
(delay prediction) or deterministic logic (routing, fleet rules, assignment).
When someone asks "which part is AI," this is your accurate answer, along
with delay prediction for the ML piece.

Say this plainly in interviews: distance-based routing and weather data are
real; delay prediction is trained on synthetic data because no real fleet
exists yet; fleet monitoring is rule-based and simulated; assignment is a
greedy baseline, not a full VRP solver. That honesty reads as more senior
than pretending it's "production" — every experienced engineer in the room
will ask "what data trained this?" and "how many requests/sec?"

## Architecture — how the workflow actually runs

```
User / Dashboard
      |
      v
FastAPI backend  (backend/main.py)
      |
      +--> Route Agent -----------> OSRM public API (real road routing)
      |
      +--> Delay Agent -----------> your trained RandomForest model
      |                             + Open-Meteo (real live weather)
      |
      +--> Fleet Agent ------------> rule-based thresholds
      |                              (or simulated telemetry generator)
      |
      +--> Assignment Agent -------> greedy nearest-driver matcher
```

There is no message queue, no orchestration engine, and no Kubernetes here —
on this scale (a handful of requests, no real-time device stream) that
infra would add complexity without adding value. If you want to talk about
scaling in an interview, the honest answer is:
- **Kafka** would matter once you have real GPS/telemetry devices streaming
  continuously — not for request/response API calls like this.
- **Kubernetes** matters once you need to run multiple replicas under load —
  a single Render/Fly.io instance is the right size for a portfolio demo.
- **LangGraph** is for orchestrating LLM-driven multi-step reasoning agents.
  These four agents are deterministic (routing math, a trained model, rule
  thresholds, a matching algorithm) — there's no LLM reasoning step here to
  orchestrate. Don't bolt it on just because it's a trendy keyword; it would
  be dead weight and an interviewer who knows LangGraph will spot that
  immediately.

## Project structure

```
logistics-ai-agent/
  backend/
    main.py                    <- FastAPI app, all 4 endpoints
    agents/
      route_agent.py           <- OSRM routing + fuel cost
      delay_agent.py           <- trained model + live weather
      fleet_agent.py           <- rule-based maintenance alerts
      assignment_agent.py      <- greedy driver-order matching
    data/
      generate_synthetic_data.py
      train_delay_model.py
      synthetic_trips.csv      <- generated, not committed to git
      delay_model.joblib       <- generated, not committed to git
    requirements.txt
  dashboard/
    app.py                     <- Streamlit UI, calls the FastAPI backend
    requirements.txt
```

## Step-by-step: run it locally

1. **Clone/create the project folder** and `cd` into it.

2. **Set up the backend**
   ```bash
   cd backend
   python3 -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Generate training data and train the delay model** (one-time step,
   run from the project root, not inside `backend/`):
   ```bash
   cd ..
   python3 backend/data/generate_synthetic_data.py
   python3 backend/data/train_delay_model.py
   ```
   This creates `backend/data/synthetic_trips.csv` and
   `backend/data/delay_model.joblib`. Without this, the delay agent still
   works but silently falls back to the heuristic formula instead of the
   trained model — check the `"method"` field in the API response to see
   which one ran.

4. **Start the backend API**
   ```bash
   uvicorn backend.main:app --reload --port 8000
   ```
   Visit `http://localhost:8000/docs` — FastAPI auto-generates an
   interactive Swagger UI where you can test every endpoint by hand before
   touching the dashboard.

5. **Set up and run the dashboard** (in a second terminal)
   ```bash
   cd dashboard
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   streamlit run app.py
   ```
   It defaults to talking to `http://localhost:8000`. Opens at
   `http://localhost:8501`.

## Free resources actually used (all no-cost, no card required)

- **OSRM** (router.project-osrm.org) — real road routing, no signup needed.
  Public server is rate-limited and not meant for heavy traffic; fine for a
  demo, mention that limitation if asked.
- **Open-Meteo** (open-meteo.com) — real live weather, no API key needed.
- **scikit-learn** — trains the delay model locally, free.
- Everything else (FastAPI, Streamlit) is open-source, self-hosted.

You do **not** need to register for OpenRouteService, get GPS hardware, or
find a fuel-price dataset to get this fully working end to end.

## Setting up the AI coordinator (optional but recommended)

This is the one agent that uses a real LLM. Without it, everything else in
the system still works — you just won't see `coordinator_decision` events
in the live feed.

1. Go to https://console.groq.com/keys, sign up with email (no credit card
   needed), and generate an API key. Takes under a minute.
2. Before starting the backend, set the environment variable:
   ```bash
   export GROQ_API_KEY=your_key_here      # Windows (cmd): set GROQ_API_KEY=your_key_here
   ```
3. Start the backend as usual (`uvicorn backend.main:app --reload --port 8000`).
   Within the first cycle you should start seeing green "🤖 AI dispatcher:"
   cards in the live feed — that's the LLM actually reasoning about each
   new order/delay/fleet situation, not a canned response.
4. Free tier limits: 14,400 requests/day, 30 requests/minute. At one
   coordinator call every 8 seconds, that's well within the limit — you
   won't hit it during normal demo use.

## Deploying it live (same pattern as your other projects)

**Backend on Render (free tier):**
1. Push this repo to GitHub.
2. On Render: New → Web Service → connect the repo.
3. Root directory: `backend`
4. Build command: `pip install -r requirements.txt`
5. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
6. Important: run the two data-generation scripts once locally and commit
   `backend/data/delay_model.joblib` to the repo (or add a build step that
   runs them) — Render's free tier doesn't reliably persist generated files
   between deploys.
7. In Render's Environment settings, add `GROQ_API_KEY` with your key so
   the coordinator agent works on the live deployment too.

**Dashboard on Streamlit Cloud:**
1. New app → point at `dashboard/app.py` in the same repo.
2. In Streamlit Cloud's "Secrets" or environment settings, set
   `BACKEND_URL` to your live Render URL (e.g.
   `https://logistics-ai-agent.onrender.com`).

## What to say about this project on your resume / in interviews

- Be specific about what's real vs simulated (see the table above) — a
  recruiter or engineer who probes and finds you claimed "production" for
  a system with no real users or data will trust the rest of your resume
  less, not more.
- A defensible one-line resume bullet: *"Built a 4-agent logistics
  system (FastAPI + scikit-learn) with live route optimization via OSRM,
  ML-based delay prediction, rule-based fleet health monitoring, and a
  greedy delivery-assignment algorithm; deployed on Render + Streamlit
  Cloud."* That's accurate and still substantial — it doesn't need
  Kafka/K8s/LangGraph to be a good project.
