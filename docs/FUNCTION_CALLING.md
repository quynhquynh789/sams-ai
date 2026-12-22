# Native Gemini function calling

```mermaid
sequenceDiagram
    actor User
    participant Web as React
    participant API as FastAPI
    participant Gemini
    participant Registry as Pydantic and tool registry
    participant Data as DB or Joblib
    User->>Web: Ask in English or Vietnamese
    Web->>API: POST /api/v1/chat
    API->>API: Authorize and load recent conversation
    API->>Gemini: History and native tool declarations
    Gemini-->>API: FunctionCall parts
    loop Bounded rounds
        API->>Registry: Validate name and arguments
        Registry->>Data: Execute read-only business operation
        Data-->>API: Structured data
        API->>Gemini: Original content and matched FunctionResponse
    end
    Gemini-->>API: Final Markdown response
    API-->>Web: Persist messages and return table/chart JSON
```

The registry defines 18 functions. Pydantic rejects arguments outside each schema. Python executes only the registered handler and encodes the result as JSON with the matching call ID. The server retains the original candidate so the SDK metadata survives the round trip. Each request allows up to four SDK rounds and ten tool calls, with network time limits. Live business tools require a valid API key and permission to share tool results with Gemini.

The SDK test uses real `GenerateContentResponse`, `FunctionCall` and `FunctionResponse` objects with a simulated provider. It checks three calls in one round, matches call IDs, validates parameters, runs two business queries and makes a forecast using a trained model. It then checks the chart data. A live test is needed to verify tool selection by the provider.
