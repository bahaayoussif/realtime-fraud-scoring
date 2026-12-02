# Real-Time Fraud Scoring

**Portfolio role:** AI Solution Architect

Scores each card transaction as it arrives and shows a live feed with decisions, plus throughput, flag rate and latency percentiles.

Stack: Python, FastAPI, React (Vite).

## Run it

Backend (Python 3.10+):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend (Node 18+), in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The dev server forwards `/api` calls to the backend on port 8000.
Interactive API docs are at http://localhost:8000/docs.

Tests:

```bash
cd backend && pytest
```

## Run it with Docker

```bash
docker compose up --build
```

Open http://localhost:8080 (API docs at http://localhost:8000/docs). The
Docker files were written carefully but could not be built in the environment
that produced this project, so treat the first build as a test.

## How it works

- `app/model.py`: logistic regression on the ULB feature layout; training report with ROC AUC, PR AUC, precision and recall.
- `app/metrics.py`: rolling latency percentiles and counts.
- `app/main.py`: `POST /api/score`, `GET /api/stream` (server-sent events), `GET /api/metrics`, `GET /api/model`.
- `kafka/`: optional producer, consumer and a single-node broker for a true streaming setup.

## Use real data

The project runs immediately on a small bundled sample. To switch to real data:

Download `creditcard.csv` from **Credit Card Fraud Detection** (ULB, Kaggle).

```bash
cd backend
python scripts/train.py --csv /path/to/creditcard.csv --threshold 0.9
TRANSACTIONS_CSV=/path/to/creditcard.csv uvicorn app.main:app --reload
```

## What is real and what is not

- The bundled transactions are **synthetic** and far easier to separate than real fraud, so the sample ROC AUC is inflated. Expect lower, more honest numbers on the ULB data.
- The default stream is an in-process replay, not Kafka. The `kafka/` scripts and compose file were written from documented usage and **not run here**.
- The simulated stream over-samples fraud (5%) so flags appear during a demo.
- Latency shown is model time inside the process, not network round-trip.
