import argparse
import csv
import json
from dataclasses import asdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from trading_bot.backtest import run_backtest
from trading_bot.broker import PaperBroker
from trading_bot.models import Candle
from trading_bot.risk import RiskEngine, RiskLimits
from trading_bot.strategy import MovingAverageCrossover


def load_csv(path: Path) -> list[Candle]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(handle)
        required = {"timestamp", "symbol", "open", "high", "low", "close", "volume"}
        if not required.issubset(rows.fieldnames or []):
            raise ValueError("CSV is missing required candle columns")
        return [
            Candle(
                timestamp=datetime.fromisoformat(row["timestamp"]),
                symbol=row["symbol"].upper(),
                open=Decimal(row["open"]),
                high=Decimal(row["high"]),
                low=Decimal(row["low"]),
                close=Decimal(row["close"]),
                volume=Decimal(row["volume"]),
            )
            for row in rows
        ]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run a deterministic paper backtest. No live orders are supported."
    )
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--fast-window", type=int, default=3)
    parser.add_argument("--slow-window", type=int, default=5)
    parser.add_argument("--initial-cash", type=Decimal, default=Decimal("100000"))
    parser.add_argument("--position-size-pct", type=Decimal, default=Decimal("5"))
    parser.add_argument("--fee-bps", type=Decimal, default=Decimal("5"))
    parser.add_argument("--slippage-bps", type=Decimal, default=Decimal("2"))
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    broker = PaperBroker(
        initial_cash=args.initial_cash,
        fee_bps=args.fee_bps,
        slippage_bps=args.slippage_bps,
    )
    risk = RiskEngine(
        RiskLimits(
            max_position_pct=args.position_size_pct,
            max_daily_loss_pct=Decimal("100"),
            max_trades_per_day=10_000,
            cooldown_seconds=0,
        )
    )
    result = run_backtest(
        candles=load_csv(args.csv_path),
        strategy=MovingAverageCrossover(
            fast_window=args.fast_window,
            slow_window=args.slow_window,
        ),
        risk_engine=risk,
        broker=broker,
        position_size_pct=args.position_size_pct,
    )
    payload = {key: str(value) for key, value in asdict(result).items()}
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0
