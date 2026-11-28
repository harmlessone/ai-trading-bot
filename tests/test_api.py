from decimal import Decimal

from fastapi.testclient import TestClient

from trading_bot.api import create_app
from trading_bot.broker import PaperBroker
from trading_bot.config import load_settings
from trading_bot.risk import RiskEngine, RiskLimits
from trading_bot.service import PaperTradingService


def build_app(*, api_key=None, rate_limit="60"):
    values = {
        "APP_ENV": "test",
        "RATE_LIMIT_HASH_KEY": "test-hash-key",
        "RATE_LIMIT_REQUESTS": rate_limit,
    }
    if api_key:
        values["API_KEY"] = api_key
    settings = load_settings(values)
    broker = PaperBroker(initial_cash=Decimal("1000"))
    risk = RiskEngine(
        RiskLimits(
            max_position_pct=Decimal("20"),
            max_daily_loss_pct=Decimal("10"),
            max_trades_per_day=10,
            cooldown_seconds=0,
        )
    )
    return create_app(
        settings=settings,
        broker=broker,
        service=PaperTradingService(broker=broker, risk_engine=risk),
    )


def test_health_identifies_paper_mode():
    response = TestClient(build_app()).get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "mode": "paper"}


def test_security_headers_and_request_id_are_present():
    response = TestClient(build_app()).get("/health/live")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["x-request-id"]


def test_api_key_is_required_when_configured():
    app = build_app(api_key="a" * 32)
    response = TestClient(app).get("/paper/account")
    authorized = TestClient(app).get(
        "/paper/account", headers={"Authorization": f"Bearer {'a' * 32}"}
    )

    assert response.status_code == 401
    assert authorized.status_code == 200


def test_paper_order_and_account_flow():
    with TestClient(build_app()) as client:
        order = client.post(
            "/paper/orders",
            json={
                "order_id": "order-1",
                "symbol": "demo-usd",
                "side": "buy",
                "quantity": "1",
                "reference_price": "100",
            },
        )
        account = client.get("/paper/account")

    assert order.status_code == 200
    assert order.json()["mode"] == "paper"
    assert account.json()["cash"] == "900"
    assert account.json()["positions"][0]["symbol"] == "DEMO-USD"


def test_risk_rejection_has_controlled_response():
    response = TestClient(build_app()).post(
        "/paper/orders",
        json={
            "order_id": "too-large",
            "symbol": "DEMO-USD",
            "side": "buy",
            "quantity": "10",
            "reference_price": "100",
        },
    )
    assert response.status_code == 422
    assert "position" in response.json()["detail"]


def test_rate_limit_returns_retry_after():
    client = TestClient(build_app(rate_limit="1"))
    assert client.get("/paper/account").status_code == 200
    blocked = client.get("/paper/account")
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) >= 1


def test_oversized_request_is_rejected():
    response = TestClient(build_app()).post(
        "/paper/orders",
        content="x" * 20_000,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json() == {"detail": "Request body is too large"}
