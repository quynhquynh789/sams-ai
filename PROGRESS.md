# AIGW201 project progress

| Phase | Result |
|---|---|
| 1. Workspace | Reviewed the AIGW201 coursework and identified the separate product requirements. |
| 2. Scaffold | Installed Python 3.12, pip, a portable Python runtime and npm dependencies. Ran React/Vite and FastAPI locally. |
| 3. Database | Alembic created the SQLite schema with foreign keys and indexes. The seed process created two user roles and the product categories. Verified migrations on a clean demo database. |
| 4. Authentication | Added JWT authentication, Argon2 hashing, protected routes, password changes and token revocation on logout. |
| 5. Retail | Added product and category management, product archiving, multi-line transactions, CSV exports and stock movement tracking. Sales and stock changes use one database transaction. |
| 6. Analytics | Added database-backed dashboards, time series, period comparisons and category analysis. Restock recommendations prioritize products predicted to move quickly. |
| 7. Generator | Seed 42 generated 14,898 sales lines across 730 days for 100 products and 10 categories. CSV totals and row counts were checked against SQLite. |
| 8. Pipeline | Validated UTF-8 and headers, cleaned records, reported errors, fingerprinted input and stored a snapshot. |
| 9. Training | Trained and evaluated a Random Forest regressor and classifier against two baselines using chronological splits. |
| 10. ML APIs | Added background jobs, polling, a model registry, artifacts, recursive revenue forecasts and classification. |
| 11. Gemini | Integrated the Google Gen AI SDK and environment-based settings. Tested the missing-key case. Live Gemini access requires a valid key. |
| 12. Function calling | Registered 18 native tools. Tested several function calls and responses in one turn using a simulated provider, with real business queries and model inference. |
| 13. Frontend | Built a responsive English-language dashboard, light and dark themes, administration pages and an assistant interface. |
| 14. Integration | Added a shared Axios client, TanStack Query, cache invalidation, downloads and API polling. |
| 15. Testing | The initial run passed 7 Pytest tests, 3 Vitest tests, 1 Playwright end-to-end test and a Vite production build. Two ambiguous Playwright locators were fixed before the successful rerun. |
| 16. Postman | Exported 65 requests from the running OpenAPI specification. The local environment keeps its token and password fields blank. |
| 17. Documentation | Added a README, nine technical guides with Mermaid diagrams, experimental files, screenshots and a PDF. Verified selectable Python, four figures and the PDF size limit. |
| 18. Coursework review | Verified Task 2 locally on synthetic data. Implemented Tasks 1 and 3 and tested their local application logic. A live business-tool round trip remains to be verified. |

## Local development

The default frontend is at http://127.0.0.1:5173 and Swagger is at http://127.0.0.1:8000/docs. The demo admin and manager passwords are configured in `backend/.env`. The final demo database was seeded separately from the Playwright test database.

## Verification scope

Local verification covered SQLite, the frontend, the backend, model artifacts, the Postman export and the PDF. SQL Server and Docker Compose remain untested. The coursework report should reflect the student's own discussion, citations and live Gemini evidence where available.
