# Database files

The SQLite database is created by Alembic in backend/sams_ai.db. The ORM declarations and the revision are under backend/app/models and backend/migrations. Use DATABASE_URL to select a different local database; see the project README for SQL Server setup. Use a disposable database for Playwright retail writes.
