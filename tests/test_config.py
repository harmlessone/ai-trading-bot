from decimal import Decimal

import pytest

from trading_bot.config import load_settings


def test_safe_defaults_are_paper_trading_values():
    settings = load_settings({"APP_ENV": "test"})

    assert settings.initial_cash == Decimal("100000")
    assert settings.max_position_pct == Decimal("10")
    assert settings.max_daily_loss_pct == Decimal("2")
    assert settings.api_key is None


def test_valid_custom_values_are_parsed():
    settings = load_settings(
        {
            "APP_ENV": "test",
            "INITIAL_CASH": "25000.50",
            "FEE_BPS": "3.5",
            "MAX_TRADES_PER_DAY": "8",
        }
    )

    assert settings.initial_cash == Decimal("25000.50")
    assert settings.fee_bps == Decimal("3.5")
    assert settings.max_trades_per_day == 8


@pytest.mark.parametrize(
    "values",
    [
        {"APP_ENV": "wrong"},
        {"APP_ENV": "test", "INITIAL_CASH": "not-money"},
        {"APP_ENV": "test", "INITIAL_CASH": "0"},
        {"APP_ENV": "test", "MAX_POSITION_PCT": "101"},
        {"APP_ENV": "test", "MAX_TRADES_PER_DAY": "0"},
        {"APP_ENV": "test", "API_KEY": "short"},
    ],
)
def test_invalid_configuration_fails_closed(values):
    with pytest.raises(ValueError):
        load_settings(values)


def test_production_requires_api_and_hash_keys():
    with pytest.raises(ValueError, match="RATE_LIMIT_HASH_KEY"):
        load_settings({"APP_ENV": "production"})

    with pytest.raises(ValueError, match="API_KEY"):
        load_settings({"APP_ENV": "production", "RATE_LIMIT_HASH_KEY": "x" * 32})
