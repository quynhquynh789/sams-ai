import pandas as pd
import pytest
from google.genai import errors, types
from time import monotonic
from sqlalchemy import func, select

from app.ai import function_calling
from app.ai.chatbot import recent_context
from app.ai.tool_registry import REGISTRY, declarations, execute
from app.database import Session
from app.machine_learning.feature_engineering import regression_rows
from app.models import Sale, SaleItem

PREFIX = "/api/v1"

def test_gemini_context_and_tool_preview():
    history = [{"role": "user" if i % 2 == 0 else "assistant", "content": str(i)} for i in range(24)]
    assert recent_context(history) == history[-12:]
    rows = [{"date": str(i), "revenue": i} for i in range(30)]
    preview = function_calling.provider_payload({"ok": True, "data": rows})
    assert preview["preview_only"] and preview["total_rows"] == 30
    assert len(preview["data"]) == 20 and len(rows) == 30
    assert preview["period_totals"]["revenue"] == sum(range(30))

@pytest.mark.parametrize("status,expected_calls", [(503, 2), (400, 1), (429, 1)])
def test_gemini_retry_is_bounded(monkeypatch, status, expected_calls):
    class Provider:
        models = None
        calls = 0

        def generate_content(self, **kwargs):
            self.calls += 1
            raise errors.APIError(status, {"error": {"message": "test", "code": status}})

    client = Provider()
    client.models = client
    monkeypatch.setattr(function_calling, "sleep", lambda seconds: None)
    with pytest.raises(errors.APIError):
        function_calling.generate(client, "test", [], types.GenerateContentConfig(), monotonic() + 10, True)
    assert client.calls == expected_calls

def data(response, status=200):
    assert response.status_code == status, response.text
    result = response.json()
    assert result["success"] is True
    return result["data"]

def test_authentication_and_roles(client, login):
    assert client.get(PREFIX + "/auth/me").status_code == 401
    assert client.post(PREFIX + "/auth/login", json={"username": "admin", "password": "bad"}).status_code == 401
    headers = login("manager")
    assert data(client.get(PREFIX + "/auth/me", headers=headers))["role"] == "manager"
    assert client.post(PREFIX + "/categories", headers=headers, json={"name": "Restricted"}).status_code == 403
    changed = data(client.post(PREFIX + "/auth/change-password", headers=headers, json={
        "current_password": "test-retail-123", "new_password": "different-password-123"}))
    assert client.get(PREFIX + "/auth/me", headers=headers).status_code == 401
    restore = {"Authorization": "Bearer " + changed["access_token"]}
    data(client.post(PREFIX + "/auth/change-password", headers=restore, json={
        "current_password": "different-password-123", "new_password": "test-retail-123"}))
    headers = login("manager")
    data(client.post(PREFIX + "/auth/logout", headers=headers))
    assert client.get(PREFIX + "/auth/me", headers=headers).status_code == 401

@pytest.fixture(scope="module")
def generated(client):
    headers = data(client.post(PREFIX + "/auth/login", json={"username": "admin", "password": "test-retail-123"}))
    auth = {"Authorization": "Bearer " + headers["access_token"]}
    return data(client.post(PREFIX + "/datasets/generate", headers=auth))

def test_dataset_validation_pipeline_and_db_consistency(client, login, generated):
    headers = login()
    assert generated["days"] == 730 and generated["products"] == 100 and generated["categories"] == 10
    with Session() as db:
        assert db.scalar(select(func.count()).select_from(SaleItem)) == generated["valid_rows"]
        assert db.scalar(select(func.sum(Sale.total_amount))) == generated["total_revenue"]
    assert client.post(PREFIX + "/datasets/upload", files={"file": ("bad.py", b"bad")}, headers=headers).status_code == 415
    assert client.post(PREFIX + "/datasets/upload", files={"file": ("bad.csv", b"invalid")}, headers=headers).status_code == 422
    csv = client.get(PREFIX + "/datasets/download", headers=headers).content
    lines = csv.splitlines()
    checked = data(client.post(PREFIX + "/datasets/validate", headers=headers,
                   files={"file": ("input.csv", b"\n".join(lines[:5] + [lines[2]]))}))
    assert checked["duplicates"] == 1 and checked["valid_rows"] == 4
    assert data(client.post(PREFIX + "/datasets/pipeline", headers=headers))["fingerprint"] == generated["fingerprint"]
    assert data(client.get(PREFIX + "/datasets", headers=headers))["pipeline"] == "processed"

def test_retail_crud_sale_inventory_and_dashboard(client, login, generated):
    headers = login()
    inventory = lambda id: data(client.get(f"{PREFIX}/products/{id}", headers=headers))
    category = data(client.post(PREFIX + "/categories", headers=headers, json={"name": "Test category"}), 201)
    payload = {"sku": "QA-ONLY", "name": "Quality test coffee", "category_id": category["id"],
               "cost_price": 10000, "selling_price": 25000, "stock_quantity": 5}
    product = data(client.post(PREFIX + "/products", headers=headers, json=payload), 201)
    item_id = product["id"]
    assert inventory(item_id)["stock_quantity"] == 5
    payload["name"] = "QA iced coffee"
    data(client.put(f"{PREFIX}/products/{item_id}", headers=headers, json=payload))
    assert inventory(item_id)["name"] == "QA iced coffee"
    before = data(client.get(PREFIX + "/dashboard/summary", headers=headers))
    request = {"items": [{"product_id": item_id, "quantity": 2, "discount": 1000}]}
    sale = data(client.post(PREFIX + "/sales", headers=headers, json=request), 201)
    assert sale["total_amount"] == 49000 and sale["total_profit"] == 29000
    assert inventory(item_id)["stock_quantity"] == 3
    invalid = {"items": [{"product_id": item_id, "quantity": 1}, {"product_id": item_id, "quantity": 10}]}
    assert client.post(PREFIX + "/sales", headers=headers, json=invalid).status_code == 409
    assert inventory(item_id)["stock_quantity"] == 3
    after = data(client.get(PREFIX + "/dashboard/summary", headers=headers))
    assert after["revenue"] - before["revenue"] == 49000
    assert after["orders"] - before["orders"] == 1
    adjustment = {"product_id": item_id, "quantity": 3, "note": "Audit test"}
    data(client.post(PREFIX + "/inventory/stock-out", headers=headers, json=adjustment))
    assert inventory(item_id)["stock_quantity"] == 0
    data(client.post(PREFIX + "/inventory/stock-in", headers=headers, json=adjustment))
    movement = data(client.get(PREFIX + "/inventory/movements", headers=headers, params={"product_id": item_id}))
    assert movement["total"] == 4
    assert sale["transaction_code"] in client.get(PREFIX + "/sales/export", headers=headers).text
    data(client.delete(f"{PREFIX}/products/{item_id}", headers=headers))
    assert inventory(item_id)["status"] == "inactive"

def test_temporal_features_exclude_target():
    index = pd.date_range("2025-01-01", periods=50)
    daily = pd.Series(range(50), index=index)
    x, y = regression_rows(daily)
    assert x.iloc[0].lag_1 == 29 and x.iloc[0].lag_7 == 23
    assert x.iloc[0].rolling_mean_30 == 14.5 and y.iloc[0] == 30

@pytest.mark.parametrize("kind", ["regression", "classification"])
def test_real_training_and_inference(client, login, generated, kind):
    headers = login()
    queued = data(client.post(PREFIX + "/ml/train/" + kind, headers=headers, json={"trees": 20}), 202)
    job = data(client.get(f"{PREFIX}/ml/training-jobs/{queued['id']}", headers=headers))
    assert job["status"] == "completed" and job["progress"] == 100, job
    metrics = data(client.get(PREFIX + "/ml/metrics/" + kind, headers=headers))
    assert metrics["test_samples"] > 0 and metrics["baseline"] and metrics["feature_importance"]
    assert client.get(f"{PREFIX}/ml/charts/{kind}_metrics.json", headers=headers).status_code == 200
    path = "sales" if kind == "regression" else kind
    result = data(client.post(PREFIX + "/ml/predict/" + path, headers=headers,
                  json={"days": 14} if kind == "regression" else {}))
    assert len(result["rows"]) == (14 if kind == "regression" else 100)
    with Session() as db:
        called = execute(db, "predict_future_sales" if kind == "regression" else "classify_product_performance", {})
        assert called["ok"] and called["data"]["rows"]

def test_tool_registry_and_chat_round_trip(client, login, generated, monkeypatch):
    assert len(REGISTRY) == len(declarations()[0].function_declarations) == 18
    with Session() as db:
        assert not execute(db, "unregistered", {})["ok"]
        assert not execute(db, "predict_future_sales", {"days": 31})["ok"]
        assert not execute(db, "get_inventory_summary", {"extra": True})["ok"]
    user = login()
    assert client.post(PREFIX + "/chat", headers=user, json={"message": "Hello"}).status_code == 503
    if client.get(PREFIX + "/ml/metrics/regression", headers=user).status_code == 409:
        queued = data(client.post(PREFIX + "/ml/train/regression", headers=user, json={"trees": 20}), 202)
        assert data(client.get(f"{PREFIX}/ml/training-jobs/{queued['id']}", headers=user))["status"] == "completed"
    recorded = []

    class Provider:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        @property
        def models(self):
            return self
        def generate_content(self, **kwargs):
            contents = list(kwargs["contents"])
            recorded.append(contents)
            if len(recorded) == 1:
                parts = [types.Part(function_call=types.FunctionCall(name="generate_revenue_chart",
                         args={"group": "weekly"}, id="tool-1")),
                         types.Part(function_call=types.FunctionCall(name="get_total_profit", args={}, id="tool-2")),
                         types.Part(function_call=types.FunctionCall(name="predict_future_sales",
                         args={"days": 7}, id="tool-3"))]
            else:
                parts = [types.Part.from_text(text="Here is the revenue trend.")]
            return types.GenerateContentResponse(candidates=[types.Candidate(content=types.Content(role="model", parts=parts))])

    monkeypatch.setattr(function_calling, "connect", Provider)
    monkeypatch.setattr(function_calling, "status", lambda: {"configured": True, "model": "test-provider",
                                                           "business_data_enabled": True})
    result = data(client.post(PREFIX + "/chat", headers=user, json={"message": "Show the sales trend"}))
    assert result["tools_used"] == ["generate_revenue_chart", "get_total_profit", "predict_future_sales"]
    assert len(result["chart"]["datasets"][0]["data"]) == 7
    parts = recorded[1][-1].parts
    assert [part.function_response.id for part in parts] == ["tool-1", "tool-2", "tool-3"]
    assert parts[0].function_response.response["ok"]
    assert len(parts[2].function_response.response["data"]["rows"]) == 7
    chat_id = result["conversation_id"]
    url = f"{PREFIX}/chat/conversations/{chat_id}"
    assert client.get(url, headers=login("manager")).status_code == 404
    assert len(data(client.get(url + "/messages", headers=user))) == 2
    regenerated = data(client.post(PREFIX + "/chat", headers=user, json={"conversation_id": chat_id, "regenerate": True}))
    assert regenerated["conversation_id"] == chat_id
    assert len(data(client.get(url + "/messages", headers=user))) == 2
    assert data(client.patch(url, headers=user, json={"title": "Sales review"}))["title"] == "Sales review"
    data(client.delete(url, headers=user))
    assert client.get(url, headers=user).status_code == 404
