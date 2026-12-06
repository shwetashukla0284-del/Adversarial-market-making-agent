from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

Side = Literal["buy", "sell"]


@dataclass(frozen=True, slots=True)
class MarketState:
    step: int
    mid_price: float
    volatility: float
    order_imbalance: float


@dataclass(frozen=True, slots=True)
class Quote:
    bid: float
    ask: float
    bid_size: int
    ask_size: int
    reservation_price: float
    half_spread: float
    risk_limit: int


@dataclass(frozen=True, slots=True)
class Fill:
    maker_side: Side
    price: float
    quantity: int


@dataclass(frozen=True, slots=True)
class StrategyConfig:
    tick_size: float = 0.01
    base_half_spread: float = 0.025
    volatility_spread_factor: float = 0.65
    toxicity_spread_factor: float = 0.12
    inventory_skew_per_unit: float = 0.004
    signal_skew_factor: float = 0.75
    volatility_risk_threshold: float = 0.25
    volatility_limit_reduction: float = 0.5
    toxicity_limit_reduction: float = 0.5
    flow_shutdown_threshold: float = 0.35
    inventory_limit: int = 50
    max_quote_size: int = 5

    def __post_init__(self) -> None:
        if type(self.inventory_limit) is not int or type(self.max_quote_size) is not int:
            raise ValueError("inventory_limit and max_quote_size must be integers")
        numeric = (
            self.tick_size,
            self.base_half_spread,
            self.volatility_spread_factor,
            self.toxicity_spread_factor,
            self.inventory_skew_per_unit,
            self.signal_skew_factor,
            self.volatility_risk_threshold,
            self.volatility_limit_reduction,
            self.toxicity_limit_reduction,
            self.flow_shutdown_threshold,
        )
        if not all(math.isfinite(value) for value in numeric):
            raise ValueError("strategy parameters must be finite")
        if self.tick_size <= 0:
            raise ValueError("tick_size must be positive")
        if self.base_half_spread <= 0:
            raise ValueError("base_half_spread must be positive")
        if self.volatility_risk_threshold <= 0:
            raise ValueError("volatility_risk_threshold must be positive")
        if self.inventory_limit <= 0 or self.max_quote_size <= 0:
            raise ValueError("inventory_limit and max_quote_size must be positive")
        if self.max_quote_size > self.inventory_limit:
            raise ValueError("max_quote_size cannot exceed inventory_limit")
        if min(
            self.volatility_spread_factor,
            self.toxicity_spread_factor,
            self.inventory_skew_per_unit,
            self.signal_skew_factor,
            self.volatility_limit_reduction,
            self.toxicity_limit_reduction,
        ) < 0:
            raise ValueError("spread and skew factors cannot be negative")
        if self.volatility_limit_reduction > 1 or self.toxicity_limit_reduction > 1:
            raise ValueError("inventory limit reductions must be between zero and one")
        if not 0 < self.flow_shutdown_threshold <= 1:
            raise ValueError("flow_shutdown_threshold must be in (0, 1]")


@dataclass(frozen=True, slots=True)
class Scenario:
    name: str
    volatility: float
    trend: float = 0.0
    mean_reversion_speed: float = 0.0
    mean_reversion_target: float = 100.0
    toxic_flow: float = 0.0
    jump_probability: float = 0.0
    jump_size: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("scenario name cannot be empty")
        if not all(
            math.isfinite(value)
            for value in (
                self.volatility,
                self.trend,
                self.mean_reversion_speed,
                self.mean_reversion_target,
                self.toxic_flow,
                self.jump_probability,
                self.jump_size,
            )
        ):
            raise ValueError("scenario parameters must be finite")
        if self.volatility < 0 or self.jump_probability < 0 or self.jump_probability > 1:
            raise ValueError("invalid volatility or jump probability")
        if not 0 <= self.mean_reversion_speed <= 1:
            raise ValueError("mean_reversion_speed must be between zero and one")
        if not 0 <= self.toxic_flow <= 1:
            raise ValueError("toxic_flow must be between 0 and 1")
