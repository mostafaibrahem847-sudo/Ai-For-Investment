"""Known-answer and invalid-input tests for ai4i.calculators.

Status: written, not tested (2026-12-23).
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from ai4i.calculators import (
    CalculationError,
    annualized_volatility,
    daily_returns,
    debt_ratio,
    debt_to_equity,
    max_drawdown,
    net_profit_margin,
    percentage_change,
    return_on_assets,
    return_on_equity,
    simple_moving_average,
)


def test_percentage_change_known_answers():
    assert percentage_change(100, 125) == Decimal("25.00")
    assert percentage_change(200, 150) == Decimal("-25.00")
    assert percentage_change(3, 4) == Decimal("33.33")
    assert percentage_change("1,000", "1,100") == Decimal("10.00")


@pytest.mark.parametrize(
    ("old", "new"),
    [(0, 10), (-5, 5), (100, True), (None, 5), ("abc", 5), ("nan", 5), (100, float("inf"))],
)
def test_percentage_change_rejects_invalid_inputs(old, new):
    with pytest.raises(CalculationError):
        percentage_change(old, new)


def test_profitability_ratios_known_answers():
    assert net_profit_margin(25, 100) == Decimal("0.2500")
    assert net_profit_margin(-10, 100) == Decimal("-0.1000")
    assert net_profit_margin(1, 3) == Decimal("0.3333")
    assert return_on_equity(30, 120) == Decimal("0.2500")
    assert return_on_equity(-5, 100) == Decimal("-0.0500")
    assert return_on_assets(30, 600) == Decimal("0.0500")


@pytest.mark.parametrize(
    ("profit", "revenue"), [(10, 0), (10, -100), ("x", 100), (True, 100)]
)
def test_net_profit_margin_rejects_invalid_inputs(profit, revenue):
    with pytest.raises(CalculationError):
        net_profit_margin(profit, revenue)


def test_leverage_ratios_known_answers():
    assert debt_to_equity(50, 200) == Decimal("0.2500")
    assert debt_to_equity(0, 100) == Decimal("0.0000")
    assert debt_ratio(75, 300) == Decimal("0.2500")


@pytest.mark.parametrize(
    ("function", "args"),
    [
        (debt_to_equity, (-1, 100)),
        (debt_to_equity, (10, 0)),
        (debt_ratio, (-1, 100)),
        (debt_ratio, (10, 0)),
        (return_on_equity, (10, 0)),
        (return_on_assets, (10, -5)),
    ],
)
def test_leverage_and_return_ratios_require_positive_denominators(function, args):
    with pytest.raises(CalculationError):
        function(*args)


def test_simple_moving_average_known_answers():
    assert simple_moving_average([1, 2, 4], 2) == [Decimal("1.5000"), Decimal("3.0000")]
    assert simple_moving_average([1, 2, 4], 3) == [Decimal("2.3333")]
    assert simple_moving_average([10, 20, 30], 1) == [
        Decimal("10.0000"),
        Decimal("20.0000"),
        Decimal("30.0000"),
    ]


@pytest.mark.parametrize("window", [0, -1, 2.5, True])
def test_simple_moving_average_rejects_bad_window(window):
    with pytest.raises(CalculationError):
        simple_moving_average([1, 2, 3], window)


def test_simple_moving_average_rejects_short_or_non_positive_prices():
    with pytest.raises(CalculationError):
        simple_moving_average([1, 2], 3)
    with pytest.raises(CalculationError):
        simple_moving_average([1, 0, 2], 2)


def test_daily_returns_known_answers():
    assert daily_returns([100, 110, 99]) == [
        Decimal("0.10000000"),
        Decimal("-0.10000000"),
    ]
    assert daily_returns([50, 75, 75]) == [
        Decimal("0.50000000"),
        Decimal("0.00000000"),
    ]


def test_daily_returns_rejects_bad_inputs():
    with pytest.raises(CalculationError):
        daily_returns([])
    with pytest.raises(CalculationError):
        daily_returns([100])
    with pytest.raises(CalculationError):
        daily_returns([100, 0])


def test_annualized_volatility_known_answers():
    prices = [100, 110, 99, 103.95]
    # Returns are exactly +10%, -10%, +5%; sample variance annualizes to 2.73.
    assert annualized_volatility(prices) == pytest.approx(1.65227116, abs=1e-7)
    assert annualized_volatility(prices, periods_per_year=1) == pytest.approx(
        0.10408330, abs=1e-7
    )
    assert annualized_volatility([100, 100, 100, 100]) == 0.0


@pytest.mark.parametrize("periods", [0, -1, 2.5, True])
def test_annualized_volatility_rejects_bad_periods(periods):
    with pytest.raises(CalculationError):
        annualized_volatility([100, 110, 120], periods_per_year=periods)


def test_annualized_volatility_rejects_short_or_non_positive_prices():
    with pytest.raises(CalculationError):
        annualized_volatility([100, 110])
    with pytest.raises(CalculationError):
        annualized_volatility([100, 0, 110])


def test_max_drawdown_known_answers():
    assert max_drawdown([100, 120, 90, 130, 104]) == Decimal("0.2500")
    assert max_drawdown([100, 110, 120]) == Decimal("0.0000")
    assert max_drawdown([100]) == Decimal("0.0000")
    assert max_drawdown([100, 50]) == Decimal("0.5000")


def test_max_drawdown_rejects_bad_inputs():
    with pytest.raises(CalculationError):
        max_drawdown([])
    with pytest.raises(CalculationError):
        max_drawdown([0])
    with pytest.raises(CalculationError):
        max_drawdown([-1, 5])
