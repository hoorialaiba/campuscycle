# CampusCycle: Smart Bicycle Demand Intelligence

A web application that shows how time, weather, holidays and season affect bicycle rental demand, estimates hourly demand, and answers questions with cited sources.

**Dataset:** [Kaggle, Bike Sharing Demand](https://www.kaggle.com/competitions/bike-sharing-demand) (not included in this repository; download it with your Kaggle account)
**Deployment link:** *add the Render static site URL*

## Features

* Dashboard: KPI cards, date / season / weather / day-type filters, hourly, monthly, weekday, weather, temperature and humidity charts, day-by-hour heatmap
* Searchable, sortable, paged records table
* Prediction and two-scenario simulator (labelled as a model estimate)
* Model page: metrics, actual against predicted, error by hour
* RAG assistant: LangChain chunking, FAISS search, LangGraph workflow, source references
* 17 Matplotlib / Seaborn charts in `notebooks/` and `reports/figures/`

## Team

|Name|GitHub|Main areas|
|-|-|-|
|*Hooria Laiba*|*[add](https://github.com/hoorialaiba/campuscycle)*

## Technologies

Python, Pandas, NumPy, Matplotlib, Seaborn, Scikit-learn, LangChain, LangGraph, FAISS, FastAPI, React, Recharts, Vite, Docker, Render

## Architecture

```
train.csv -> data.py (clean, features) -> model.py (Linear Regression)
                                       -> analytics.py (aggregations)
knowledge/ -> rag.py (split -> embed -> FAISS -> LangGraph -> LLM)
                        FastAPI (main.py)  <->  React + Recharts
```

## Setup

Needs Python 3.13 and Node 22.

1. Put `train.csv` in `data/raw/`.
2. `cp .env.example .env` and add a free Gemini or Groq key (optional).
3. Backend:

```bash
python -m venv .venv \&\& source .venv/bin/activate    # Windows: .venv\\Scripts\\activate
pip install -r requirements-dev.txt
python scripts/fetch\_documents.py                     # published reports for the assistant
cd backend \&\& uvicorn app.main:app --reload
```

4. Frontend, in a second terminal:

```bash
cd frontend \&\& npm install \&\& npm run dev
```

Open http://localhost:5173. API docs are at http://localhost:8000/docs.

With Docker instead: `docker compose up --build`.

## API

|Method|Path|Purpose|
|-|-|-|
|GET|`/api/health`|Status, active language model and search method|
|GET|`/api/meta`|Date range and cleaning log|
|GET|`/api/summary`|KPIs and chart data; filters `start`, `end`, `season`, `weather`, `workingday`|
|GET|`/api/records`|Same filters plus `page`, `size`, `sort`, `order`, `search`|
|POST|`/api/predict`|`{date, hour, weather, temp, humidity, windspeed, holiday}`|
|POST|`/api/simulate`|`{baseline, scenario}`, returns 24 hourly estimates for each|
|GET|`/api/model`|Metrics, split, daily and hourly errors|
|POST|`/api/ask`|`{question}`, returns answer and sources|

## Results

Test period 1 July to 19 December 2012 (2,735 hours), chronological split.

|Model|Validation RMSE|Test MAE|Test RMSE|Test R²|
|-|-|-|-|-|
|Naive baseline (hour x day-type average)|138.2|102.2|144.4|0.554|
|Linear Regression (required baseline)|122.3|103.6|133.2|0.621|
|+ hour x working-day terms|102.3|79.9|102.2|0.776|
|+ interaction, log target|334.1|58.1|95.2|0.806|
|**+ interaction, square-root target (used)**|**84.5**|**57.5**|**81.5**|**0.858**|

See `reports/project\_report.md` for the method and its limits.

## Screenshots

!\[Overview](reports/screenshots/overview.png)
!\[Simulator](reports/screenshots/predict.png)

## Tests

```bash
cd backend \&\& pytest
```

## Deployment on Render

Both services are described in `render.yaml`.

1. Push this repository to GitHub.
2. In Render: **New > Blueprint**, select the repository. It creates `campuscycle-api` (Web Service, Docker) and `campuscycle-web` (Static Site). Leave a value blank if you do not know it yet.
3. On `campuscycle-api` > Environment, add a **Secret File** named `train.csv` with the file's contents, and set `GOOGLE\_API\_KEY` (or `GROQ\_API\_KEY`).
4. Set `CORS\_ORIGINS` on the API to the static site's exact address, and `VITE\_API\_URL` on the static site to the API's address.
5. Redeploy both. Check `https://<api>/api/health`, then every page of the site.

Free web services sleep when idle and take about a minute to wake, and have 512 MB of memory, so open the dashboard shortly before showing it. If the API runs out of memory, set `EMBEDDINGS=hashing`.

`knowledge/external/` is not committed, so the deployed assistant has only the Markdown notes unless you add documents you are allowed to redistribute there and remove that line from `.gitignore`.

## Team workflow

Its an individual project and I commit the project on github

## Acknowledgement

Built with help from an AI coding assistant, as the course permits.

