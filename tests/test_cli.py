import json
from pathlib import Path

from trading_bot.cli import load_csv, main

SAMPLE = Path(__file__).parents[1] / "sample_data" / "synthetic_prices.csv"


def test_sample_csv_is_valid_synthetic_data():
    candles = load_csv(SAMPLE)
    assert len(candles) == 18
    assert {candle.symbol for candle in candles} == {"DEMO-USD"}


def test_cli_prints_machine_readable_result(capsys):
    assert main([str(SAMPLE), "--fast-window", "2", "--slow-window", "3"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["symbol"] == "DEMO-USD"
    assert "return_pct" in payload
