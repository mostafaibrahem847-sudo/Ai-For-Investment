"""Deterministic financial and descriptive technical calculators.

Status: written, not tested (2026-12-23).

No function here recommends, scores, ranks, or times a trade. Undefined inputs
raise CalculationError so callers show a data gap instead of a fabricated number.
"""

from __future__ import annotations

import math
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Iterable


class CalculationError(ValueError):
    """Raised when a calculation is undefined for the supplied data."""


_RATIO_PLACES = Decimal("0.0001")
_PERCENT_PLACES = Decimal("0.01")
_RETURN_PLACES = Decimal("0.00000001")


def _dec(value: object, name: str) -> Decimal:
    if isinstance(value, bool) or value is None:
        raise CalculationError(f"{name} must be a number")
    if isinstance(value, Decimal):
        number = value
    elif isinstance(value, (int, float)):
        try:
            number = Decimal(str(value))
        except InvalidOperation as exc:
            raise CalculationError(f"{name} must be a number") from exc
    elif isinstance(value, str):
        try:
            number = Decimal(value.strip().replace(",", ""))
        except InvalidOperation as exc:
            raise CalculationError(f"{name} must be a number") from exc
    else:
        raise CalculationError(f"{name} must be a number")
    if not number.is_finite():
        raise CalculationError(f"{name} must be a finite number")
    return number


def _quantize(value: Decimal, places: Decimal) -> Decimal:
    return value.quantize(places, rounding=ROUND_HALF_UP)


def _prices(prices: Iterable[object]) -> list[Decimal]:
    values = [_dec(price, "price") for price in prices]
    if any(price <= 0 for price in values):
        raise CalculationError("prices must be positive")
    return values


def percentage_change(old: object, new: object) -> Decimal:
    """Percent change from a positive base, e.g. 100 -> 125 gives 25.00."""
    old_value = _dec(old, "old")
    new_value = _dec(new, "new")
    if old_value <= 0:
        raise CalculationError("old value must be positive")
    return _quantize(
        (new_value - old_value) / old_value * Decimal("100"), _PERCENT_PLACES
    )


def net_profit_margin(net_profit: object, revenue: object) -> Decimal:
    """Net profit divided by revenue (ratio, not percent)."""
    profit = _dec(net_profit, "net_profit")
    revenue_value = _dec(revenue, "revenue")
    if revenue_value <= 0:
        raise CalculationError("revenue must be positive")
    return _quantize(profit / revenue_value, _RATIO_PLACES)


def debt_to_equity(total_debt: object, total_equity: object) -> Decimal:
    """Total debt divided by total equity (ratio)."""
    debt = _dec(total_debt, "total_debt")
    equity = _dec(total_equity, "total_equity")
    if debt < 0:
        raise CalculationError("total_debt must not be negative")
    if equity <= 0:
        raise CalculationError("total_equity must be positive")
    return _quantize(debt / equity, _RATIO_PLACES)


def debt_ratio(total_debt: object, total_assets: object) -> Decimal:
    """Total debt divided by total assets (ratio)."""
    debt = _dec(total_debt, "total_debt")
    assets = _dec(total_assets, "total_assets")
    if debt < 0:
        raise CalculationError("total_debt must not be negative")
    if assets <= 0:
        raise CalculationError("total_assets must be positive")
    return _quantize(debt / assets, _RATIO_PLACES)


def return_on_equity(net_profit: object, total_equity: object) -> Decimal:
    """Net profit divided by total equity (ratio)."""
    profit = _dec(net_profit, "net_profit")
    equity = _dec(total_equity, "total_equity")
    if equity <= 0:
        raise CalculationError("total_equity must be positive")
    return _quantize(profit / equity, _RATIO_PLACES)


def return_on_assets(net_profit: object, total_assets: object) -> Decimal:
    """Net profit divided by total assets (ratio)."""
    profit = _dec(net_profit, "net_profit")
    assets = _dec(total_assets, "total_assets")
    if assets <= 0:
        raise CalculationError("total_assets must be positive")
    return _quantize(profit / assets, _RATIO_PLACES)


def simple_moving_average(prices: Iterable[object], window: int) -> list[Decimal]:
    """Average of each trailing window of prices."""
    if isinstance(window, bool) or not isinstance(window, int) or window < 1:
        raise CalculationError("window must be a positive integer")
    values = _prices(prices)
    if len(values) < window:
        raise CalculationError("not enough prices for this window")
    divisor = Decimal(window)
    result: list[Decimal] = []
    for end in range(window, len(values) + 1):
        chunk = values[end - window : end]
        result.append(_quantize(sum(chunk, Decimal("0")) / divisor, _RATIO_PLACES))
    return result


def daily_returns(prices: Iterable[object]) -> list[Decimal]:
    """Close-to-close simple returns as ratios (not percent)."""
    values = _prices(prices)
    if len(values) < 2:
        raise CalculationError("at least two prices are required")
    returns: list[Decimal] = []
    for previous, current in zip(values, values[1:]):
        returns.append(_quantize((current - previous) / previous, _RETURN_PLACES))
    return returns


def annualized_volatility(
    prices: Iterable[object], periods_per_year: int = 252
) -> float:
    """Sample standard deviation of returns scaled by sqrt(periods_per_year)."""
    if (
        isinstance(periods_per_year, bool)
        or not isinstance(periods_per_year, int)
        or periods_per_year <= 0
    ):
        raise CalculationError("periods_per_year must be a positive integer")
    values = _prices(prices)
    if len(values) < 3:
        raise CalculationError("at least three prices are required")
    returns = [
        float((current - previous) / previous)
        for previous, current in zip(values, values[1:])
    ]
    mean = sum(returns) / len(returns)
    variance = sum((item - mean) ** 2 for item in returns) / (len(returns) - 1)
    return round(math.sqrt(variance) * math.sqrt(periods_per_year), 8)


def max_drawdown(prices: Iterable[object]) -> Decimal:
    """Largest peak-to-trough fall as a positive ratio (0 if never below peak)."""
    values = _prices(prices)
    if not values:
        raise CalculationError("at least one price is required")
    peak = values[0]
    worst = Decimal("0")
    for price in values:
        if price > peak:
            peak = price
        drawdown = (peak - price) / peak
        if drawdown > worst:
            worst = drawdown
    return _quantize(worst, _RATIO_PLACES)
