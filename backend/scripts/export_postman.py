import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
BASE = "http://127.0.0.1:8000"
ITEMS = {"categories": "categoryId", "products": "productId", "sales": "saleId", "conversations": "conversationId",
         "training-jobs": "jobId", "models": "modelId"}
VARIABLES = {"baseUrl": BASE, "username": "admin", "password": "", "token": "", "categoryId": "1", "productId": "1",
             "saleId": "1", "conversationId": "1", "jobId": "1", "modelId": "1", "kind": "regression",
             "chartName": "feature_importance.png"}
BODIES = {
    "/auth/login": {"username": "{{username}}", "password": "{{password}}"},
    "/auth/change-password": {"current_password": "{{password}}", "new_password": "replace-with-local-secret"},
    "/categories": {"name": "Postman category", "description": "Local verification"},
    "/products": {"sku": "POSTMAN-NEW", "name": "Postman product", "category_id": 1,
                  "cost_price": 10000, "selling_price": 25000},
    "/sales": {"items": [{"product_id": 1, "quantity": 1}]},
    "/inventory/stock-in": {"product_id": 1, "quantity": 2, "note": "Postman stock in"},
    "/inventory/stock-out": {"product_id": 1, "quantity": 1, "note": "Postman stock out"},
    "/ml/train/{kind}": {"trees": 80},
    "/ml/predict/sales": {"days": 7},
    "/ml/predict/classification": {},
    "/chat": {"message": "Show sales revenue for the past week."},
    "/chat/conversations": {"title": "Postman conversation"},
}
TAGS = {"Authentication": "Authentication", "System": "System", "AI assistant": "Chat"}

def substitute(path):
    chunks = path.strip("/").split("/")
    for index, part in enumerate(chunks):
        if part.startswith("{"):
            name = part.strip("{}")
            name = {"name": "chartName", "item_id": ITEMS.get(chunks[index - 1]), "kind": "kind"}.get(name, name)
            chunks[index] = "{{" + name + "}}"
    return chunks

def main():
    with urlopen(BASE + "/openapi.json", timeout=10) as response:
        spec = json.load(response)
    groups = {}
    for path, operations in spec["paths"].items():
        short = path.removeprefix("/api/v1")
        for verb, schema in operations.items():
            tag = schema.get("tags", ["System"])[0]
            group = TAGS.get(tag, short.split("/")[1].title())
            chunks = substitute(path)
            parameters = [{"key": item["name"], "value": str(item["schema"].get("default", "")),
                           "disabled": not item.get("required", False)}
                          for item in schema.get("parameters", []) if item["in"] == "query"]
            request = {"method": verb.upper(), "header": [], "url": {
                "raw": "{{baseUrl}}/" + "/".join(chunks), "host": ["{{baseUrl}}"], "path": chunks, "query": parameters},
                "description": f"{verb.upper()} {path}"}
            item = {"name": f"{verb.upper()} {short}", "request": request}
            if short in {"/auth/login", "/health"}:
                request["auth"] = {"type": "noauth"}
            if short == "/auth/login":
                item["event"] = [{"listen": "test", "script": {"type": "text/javascript", "exec": [
                    "if (pm.response.code === 200) pm.environment.set('token', pm.response.json().data.access_token);"
                ]}}]
            contents = schema.get("requestBody", {}).get("content", {})
            if "multipart/form-data" in contents:
                request["body"] = {"mode": "formdata", "formdata": [{"key": "file", "type": "file", "src": []}]}
            elif "application/json" in contents:
                key = short.replace("/{item_id}", "")
                payload = BODIES.get(key, {})
                request["body"] = {"mode": "raw", "raw": json.dumps(payload, indent=2),
                                   "options": {"raw": {"language": "json"}}}
            groups.setdefault(group, []).append(item)
    collection = {"info": {"name": "SAM'S AI Retail API", "description": "Local development API. Set a local password in your private Postman environment. Use a synthetic database for writes.",
                           "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
                  "auth": {"type": "bearer", "bearer": [{"key": "token", "value": "{{token}}", "type": "string"}]},
                  "item": [{"name": name, "item": items} for name, items in sorted(groups.items())]}
    environment = {"name": "SAMS AI Local", "_postman_variable_scope": "environment",
                   "values": [{"key": key, "value": value, "type": "secret" if key in {"password", "token"} else "default",
                               "enabled": True} for key, value in VARIABLES.items()]}
    output = ROOT / "postman"
    output.mkdir(exist_ok=True)
    for filename, record in (("SAMS_AI.postman_collection.json", collection), ("Local.postman_environment.json", environment)):
        (output / filename).write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(f"Exported {sum(map(len, groups.values()))} Postman requests.")

if __name__ == "__main__":
    main()
