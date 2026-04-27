"""
Mock Risk Scoring API for the support engineer interview case.

Run with:
    pip install fastapi uvicorn
    uvicorn mock_api:app --reload --port 8000

Endpoint:
    POST http://localhost:8000/v1/risk/score
"""
from fastapi import FastAPI, Request, HTTPException
from datetime import datetime

app = FastAPI(title="Mock Risk Scoring API")

VALID_API_KEY = "osc_test_sk_abc123def456"


@app.get("/")
async def root():
    return {
        "service": "Mock Risk Scoring API",
        "version": "1.0",
        "endpoint": "POST /v1/risk/score",
    }


@app.post("/v1/risk/score")
async def score_transaction(request: Request):
    # ---------- 1. Auth check ----------
    auth_header = request.headers.get("authorization", "")
    if not auth_header:
        raise HTTPException(
            status_code=401,
            detail={
                "error": "unauthorized",
                "message": "Missing Authorization header.",
            },
        )

    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail={
                "error": "unauthorized",
                "message": (
                    "Authorization header must use the Bearer scheme. "
                    "Example: 'Authorization: Bearer <api_key>'"
                ),
            },
        )

    token = auth_header[len("Bearer "):].strip()
    if token != VALID_API_KEY:
        raise HTTPException(
            status_code=401,
            detail={"error": "unauthorized", "message": "Invalid API key."},
        )

    # ---------- 2. Content-Type & JSON ----------
    content_type = request.headers.get("content-type", "")
    if "application/json" not in content_type:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "invalid_content_type",
                "message": f"Expected application/json, got '{content_type}'.",
            },
        )

    try:
        body = await request.json()
    except Exception:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_json", "message": "Request body is not valid JSON."},
        )

    # ---------- 3. Top-level required fields ----------
    required = ["transaction_id", "amount", "currency", "timestamp", "customer", "payment_method"]
    for field in required:
        if field not in body:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "validation_error",
                    "field": field,
                    "message": f"Required field '{field}' is missing.",
                },
            )

    # ---------- 4. Timestamp must be ISO 8601 string ----------
    ts = body["timestamp"]
    if not isinstance(ts, str):
        raise HTTPException(
            status_code=400,
            detail={
                "error": "validation_error",
                "field": "timestamp",
                "message": (
                    f"Expected an ISO 8601 datetime string "
                    f"(e.g. '2026-04-27T14:30:00Z'), got {type(ts).__name__}: {ts!r}."
                ),
            },
        )
    try:
        datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "validation_error",
                "field": "timestamp",
                "message": f"Invalid ISO 8601 format: '{ts}'.",
            },
        )

    # ---------- 5. Amount must be a number ----------
    amount = body["amount"]
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        raise HTTPException(
            status_code=400,
            detail={
                "error": "validation_error",
                "field": "amount",
                "message": f"Expected a number, got {type(amount).__name__}: {amount!r}.",
            },
        )

    # ---------- 6. Customer must be a nested object ----------
    customer = body["customer"]
    if not isinstance(customer, dict):
        raise HTTPException(
            status_code=400,
            detail={
                "error": "validation_error",
                "field": "customer",
                "message": "Expected an object with 'id', 'email', and 'ip_address'.",
            },
        )

    customer_required = ["id", "email", "ip_address"]
    missing = [f for f in customer_required if f not in customer]
    if missing:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "validation_error",
                "field": "customer",
                "message": f"Customer object missing required fields: {missing}.",
            },
        )

    # ---------- All good ----------
    return {
        "transaction_id": body["transaction_id"],
        "risk_score": 17,
        "decision": "approve",
        "confidence": "high",
        "warnings": [],
    }
