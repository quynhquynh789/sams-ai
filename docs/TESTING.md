# Testing

From `backend`, run `python -m pytest -q` using the environment where the backend dependencies are installed. The suite uses SQLite and a temporary data directory and performs real model training and inference.

From `frontend`, run `npm.cmd test` followed by `npm.cmd run build`. Run Playwright while Uvicorn and Vite are active. Use a database with synthetic data because the browser test creates a product and a transaction, uploads the CSV again and retrains a model. Set `SAMS_TEST_PASSWORD` to the local admin password, then run `npx.cmd playwright install chromium` and `npx.cmd playwright test`. If the browser is installed in the workspace, set `PLAYWRIGHT_BROWSERS_PATH="$PWD/.playwright"`.

Once Gemini is configured, ask an English question about total revenue, then ask for next week's forecast and refer back to the prior answer. Compare the tool name, figures and chart with the Dashboard and Sales Prediction pages. Save a screenshot with sensitive information removed for your evidence. Local tests cover the missing-key case and use a simulated SDK provider.
