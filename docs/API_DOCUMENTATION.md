# API documentation

The API prefix is `/api/v1`. Swagger lists operations, types and parameters. The Postman collection is generated from the running application's OpenAPI schema. [Swagger](http://127.0.0.1:8000/docs) · [Postman collection](../postman/SAMS_AI.postman_collection.json)

| API | Operations |
|---|---|
| /auth | Sign in, view profile, change password and sign out |
| /dashboard, /analytics | KPIs, growth, time series, categories and products |
| /categories, /products | Category and product management |
| /sales, /inventory | Transactions, CSV exports, stock and movement history |
| /datasets, /ml | CSV files, pipeline, background jobs, evaluation and inference |
| /chat | Conversations, history, titles and function calling |
| /health, /system | API health, model configuration and database connectivity |

Successful JSON responses use `{success: true, data: ..., error: null}`. Errors contain `error.message` and validation details where available. Downloads retain their CSV, PNG or JSON formats. Health and sign-in are public. Other operations require a JWT. In Swagger, call `POST /auth/login` and paste `data.access_token` into Authorize. Other clients send the header `Authorization: Bearer <token>`. Administrators manage categories, archive products, replace datasets and train models. Managers can record sales and view results.

To train, send the training POST request with `{"trees":80}`. The API returns HTTP 202 and a job ID. Poll the training-job endpoint and wait for completion before requesting metrics or predictions. HTTP 409 covers a missing model, an active job or insufficient stock. HTTP 422 covers invalid schemas or imports. Chat returns HTTP 503 when the assistant is unconfigured. Reading configuration status alone does not contact Gemini.
