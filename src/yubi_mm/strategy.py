from __future__ import annotations

import math

from yubi_mm.models import MarketState, Quote, StrategyConfig


def _floor_to_tick(price: float, tick: float) -> float:
    return math.floor(price / tick + 1e-10) * tick


def _ceil_to_tick(price: float, tick: float) -> float:
    return math.ceil(price / tick - 1e-10) * tick


class MarketMakingStrategy:
    def __init__(self, config: StrategyConfig | None = None) -> None:
        self.config = config or StrategyConfig()

    def quote(self, state: MarketState, inventory: int) -> Quote:
        config = self.config
        if not math.isfinite(state.mid_price) or state.mid_price <= 0:
            raise ValueError("mid_price must be finite and positive")
        if not math.isfinite(state.volatility) or state.volatility < 0:
            raise ValueError("volatility must be finite and non-negative")
        if not math.isfinite(state.order_imbalance) or not -1 <= state.order_imbalance <= 1:
            raise ValueError("order_imbalance must be between -1 and 1")
        if type(inventory) is not int:
            raise ValueError("inventory must be an integer")
        if abs(inventory) > config.inventory_limit:
            raise ValueError("inventory is outside the configured risk limit")

        toxicity = abs(state.order_imbalance)
        volatility_pressure = min(state.volatility / config.volatility_risk_threshold, 1.0)
        risk_limit = max(
            1,
            math.floor(
                config.inventory_limit
                * (1 - config.volatility_limit_reduction * volatility_pressure)
                * (1 - config.toxicity_limit_reduction * toxicity)
            ),
        )
        reservation = (
            state.mid_price
            - inventory * config.inventory_skew_per_unit
            + state.order_imbalance * state.volatility * config.signal_skew_factor
        )
        half_spread = (
            config.base_half_spread
            + state.volatility * config.volatility_spread_factor
            + toxicity * config.toxicity_spread_factor
        )
        raw_bid = reservation - half_spread
        raw_ask = reservation + half_spread

        bid = max(config.tick_size, _floor_to_tick(raw_bid, config.tick_size))
        ask = max(bid + config.tick_size, _ceil_to_tick(raw_ask, config.tick_size))
        bid_signal_size = (
            0
            if state.order_imbalance <= -config.flow_shutdown_threshold
            else math.floor(config.max_quote_size * (1 + state.order_imbalance))
        )
        ask_signal_size = (
            0
            if state.order_imbalance >= config.flow_shutdown_threshold
            else math.floor(config.max_quote_size * (1 - state.order_imbalance))
        )
        bid_size = min(
            config.max_quote_size,
            max(0, risk_limit - inventory),
            bid_signal_size,
        )
        ask_size = min(
            config.max_quote_size,
            max(0, risk_limit + inventory),
            ask_signal_size,
        )

        return Quote(
            bid=bid,
            ask=ask,
            bid_size=bid_size,
            ask_size=ask_size,
            reservation_price=reservation,
            half_spread=half_spread,
            risk_limit=risk_limit,
        )
