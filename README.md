# Sam's AI - Intelligent Retail Management System

A local retail management application for a shop and cafe. The interface is in English, transactions use VND, and business dates follow Asia/Ho_Chi_Minh. The demo uses synthetic sales data.

## Run on Windows with PowerShell

Open two terminals in the `sams-ai` folder. Use Python 3.12, Node.js 24 and npm.

### Backend

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m scripts.bootstrap --synthetic --train
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Set `JWT_SECRET_KEY` to a random secret of at least 32 characters to preserve signed sessions across server restarts. On first run, bootstrap creates the admin and manager accounts from `INITIAL_ADMIN_PASSWORD` and `INITIAL_MANAGER_PASSWORD`, or generates and displays a password once. Account passwords can be changed in Settings. The initial password settings apply when creating accounts.

The demo database and dataset are under `backend/data/demo`. Install from `requirements.lock.txt` to reproduce the tested dependency versions.

### Frontend

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

- [Local application](http://127.0.0.1:5173/)
- [Swagger UI](http://127.0.0.1:8000/docs)
- [API health](http://127.0.0.1:8000/api/v1/health)

If the frontend origin changes, add the new origin to `CORS_ORIGINS`. To change the API address, copy `frontend/.env.example` to `frontend/.env` and set `VITE_API_BASE_URL`.

## Gemini

Set `GEMINI_API_KEY` and `GEMINI_MODEL` in `backend/.env` and restart Uvicorn. Choose a model that supports function calling and is available to your API key. The integration was configured with `gemini-3.5-flash-lite`. [Gemini model list](https://ai.google.dev/gemini-api/docs/models)

Set `ALLOW_GEMINI_BUSINESS_DATA=true` to allow the assistant to send tool results to Gemini. Use synthetic data for the coursework demo. With this setting disabled, chat prompts and conversation history can still go to Gemini when you use the assistant. Dashboard, Analytics, Datasets and Machine Learning work with SQLite without a Gemini key.

## Data and verification

- `python -m scripts.bootstrap --synthetic --train` applies migrations, seeds the demo, exports CSV data, runs the pipeline and trains both models.
- The default SQLite file is `backend/sams_ai.db`. `backend/data` stores CSV data, Joblib models and versioned results. `reports` contains public evidence generated from synthetic data.
- Use a separate database for new data experiments. Synthetic generation requires a database with no sales transactions. Uploaded CSV data is used for the pipeline and machine learning.
- SQL Server uses `DATABASE_URL=mssql+pyodbc://...` with `pyodbc` and Microsoft's ODBC driver. These run instructions were tested with SQLite.
- After uploading data, retrain and check the dataset fingerprint and model version before using the results.
- [Testing guide](docs/TESTING.md), [coursework mapping](docs/COURSEWORK_MAPPING.md) and [user guide](docs/USER_GUIDE.md).

For Docker Compose, set the initial passwords and JWT secret in `backend/.env`, run `docker compose up --build` and then run `docker compose exec backend python -m scripts.bootstrap --synthetic --train`. The configured ports bind to loopback. Project verification used local Python and Node.js.
