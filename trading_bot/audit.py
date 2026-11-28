import json
import sqlite3
from dataclasses import asdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Protocol

from trading_bot.models import Fill, Side


class AuditStore(Protocol):
    def initialize(self) -> None: ...

    def append_fill(self, fill: Fill, *, realized_pnl: Decimal) -> None: ...

    def load_fill_events(self) -> list[tuple[Fill, Decimal]]: ...


class NullAuditStore:
    def initialize(self) -> None:
        return None

    def append_fill(self, fill: Fill, *, realized_pnl: Decimal) -> None:
        return None

    def load_fill_events(self) -> list[tuple[Fill, Decimal]]:
        return []


class SqliteAuditStore:
    def __init__(self, database_path: str):
        self._database_path = database_path

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._database_path, timeout=5)
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA busy_timeout=5000")
        return connection

    def initialize(self) -> None:
        Path(self._database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS fills (
                    order_id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    quantity TEXT NOT NULL,
                    price TEXT NOT NULL,
                    fee TEXT NOT NULL,
                    realized_pnl TEXT NOT NULL,
                    executed_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )

    def append_fill(self, fill: Fill, *, realized_pnl: Decimal) -> None:
        payload = {
            **asdict(fill),
            "side": fill.side.value,
            "quantity": str(fill.quantity),
            "price": str(fill.price),
            "fee": str(fill.fee),
            "executed_at": fill.executed_at.isoformat(),
        }
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO fills (
                    order_id, symbol, side, quantity, price, fee,
                    realized_pnl, executed_at, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    fill.order_id,
                    fill.symbol,
                    fill.side.value,
                    str(fill.quantity),
                    str(fill.price),
                    str(fill.fee),
                    str(realized_pnl),
                    fill.executed_at.isoformat(),
                    json.dumps(payload, sort_keys=True),
                ),
            )

    def count_fills(self) -> int:
        with self._connect() as connection:
            row = connection.execute("SELECT COUNT(*) FROM fills").fetchone()
        return int(row[0]) if row else 0

    def load_fill_events(self) -> list[tuple[Fill, Decimal]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT order_id, symbol, side, quantity, price, fee,
                       realized_pnl, executed_at
                FROM fills
                ORDER BY executed_at, order_id
                """
            ).fetchall()
        return [
            (
                Fill(
                    order_id=order_id,
                    symbol=symbol,
                    side=Side(side),
                    quantity=Decimal(quantity),
                    price=Decimal(price),
                    fee=Decimal(fee),
                    executed_at=datetime.fromisoformat(executed_at),
                ),
                Decimal(realized_pnl),
            )
            for (
                order_id,
                symbol,
                side,
                quantity,
                price,
                fee,
                realized_pnl,
                executed_at,
            ) in rows
        ]
