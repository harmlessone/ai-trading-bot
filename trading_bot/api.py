from contextlib import asynccontextmanager
from dataclasses import asdict
from decimal import Decimal
from time import perf_counter
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, Field

from trading_bot.audit import SqliteAuditStore
from trading_bot.broker import BrokerRejectedError, PaperBroker
from trading_bot.config import Settings, load_settings
from trading_bot.models import Order, Side, utc_now
from trading_bot.risk import RiskEngine, RiskLimits, RiskRejectedError
from trading_bot.security import (
    InMemoryRateLimiter,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
    valid_api_key,
)
from trading_bot.service import PaperTradingService


class OrderRequest(BaseModel):
    order_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    symbol: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9-]+$")
    side: Side
    quantity: Decimal = Field(gt=0, max_digits=28, decimal_places=10)
    reference_price: Decimal = Field(gt=0, max_digits=28, decimal_places=10)


class LiveResponse(BaseModel):
    status: str
    mode: str


def _request_id(request: Request) -> str:
    try:
        return str(UUID(request.headers.get("x-request-id", "")))
    except ValueError:
        return str(uuid4())


def create_app(
    *,
    settings: Settings,
    broker: PaperBroker,
    service: PaperTradingService,
) -> FastAPI:
    limiter = InMemoryRateLimiter(
        limit=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
        hash_key=settings.rate_limit_hash_key,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        broker.initialize()
        yield

    app = FastAPI(
        title="AI Paper Trading Bot",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.environment != "production" else None,
        redoc_url=None,
    )
    app.add_middleware(
        RequestSizeLimitMiddleware,
        max_bytes=settings.max_request_bytes,
    )
    app.add_middleware(SecurityHeadersMiddleware)

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = _request_id(request)
        started = perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["Server-Timing"] = (
            f"app;dur={round((perf_counter() - started) * 1000, 2)}"
        )
        return response

    def protect(request: Request, response: Response) -> None:
        if not valid_api_key(request, settings.api_key):
            raise HTTPException(
                status_code=401,
                detail="Authentication required",
                headers={"WWW-Authenticate": "Bearer"},
            )
        client = request.client.host if request.client else "unknown"
        decision = limiter.check(client)
        response.headers["X-RateLimit-Remaining"] = str(decision.remaining)
        if not decision.allowed:
            raise HTTPException(
                status_code=429,
                detail="Too many requests",
                headers={"Retry-After": str(decision.retry_after_seconds)},
            )

    @app.get("/health/live", response_model=LiveResponse)
    def live() -> LiveResponse:
        return LiveResponse(status="ok", mode="paper")

    @app.get("/health/ready", response_model=LiveResponse)
    def ready() -> LiveResponse:
        return LiveResponse(status="ok", mode="paper")

    @app.get("/paper/account")
    def account(request: Request, response: Response):
        protect(request, response)
        snapshot = service.account()
        return {
            "cash": str(snapshot.cash),
            "equity": str(snapshot.equity),
            "realized_pnl": str(snapshot.realized_pnl),
            "positions": [
                {
                    **asdict(position),
                    "quantity": str(position.quantity),
                    "average_price": str(position.average_price),
                }
                for position in snapshot.positions
            ],
        }

    @app.post("/paper/orders")
    def place_order(payload: OrderRequest, request: Request, response: Response):
        protect(request, response)
        order = Order(
            order_id=payload.order_id,
            symbol=payload.symbol.upper(),
            side=payload.side,
            quantity=payload.quantity,
            created_at=utc_now(),
        )
        try:
            fill = service.place_order(order, reference_price=payload.reference_price)
        except (RiskRejectedError, BrokerRejectedError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {
            "order_id": fill.order_id,
            "symbol": fill.symbol,
            "side": fill.side.value,
            "quantity": str(fill.quantity),
            "price": str(fill.price),
            "fee": str(fill.fee),
            "executed_at": fill.executed_at.isoformat(),
            "mode": "paper",
        }

    return app


def build_default_app() -> FastAPI:
    settings = load_settings()
    audit = SqliteAuditStore(settings.database_path)
    broker = PaperBroker(
        initial_cash=settings.initial_cash,
        fee_bps=settings.fee_bps,
        slippage_bps=settings.slippage_bps,
        audit_store=audit,
    )
    risk = RiskEngine(
        RiskLimits(
            max_position_pct=settings.max_position_pct,
            max_daily_loss_pct=settings.max_daily_loss_pct,
            max_trades_per_day=settings.max_trades_per_day,
            cooldown_seconds=settings.cooldown_seconds,
        )
    )
    return create_app(
        settings=settings,
        broker=broker,
        service=PaperTradingService(broker=broker, risk_engine=risk),
    )
