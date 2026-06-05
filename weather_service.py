"""Weather service with TTL cache used for unit testing practice."""

from __future__ import annotations

import time
from typing import Callable


class WeatherAPI:
    """External weather API interface."""

    def get_temperature(self, city: str) -> float:
        """Return current temperature for city from an external provider."""
        raise NotImplementedError


class WeatherService:
    """Read temperatures through API and cache them for a configured TTL."""

    def __init__(
        self,
        api: WeatherAPI,
        ttl_seconds: int = 300,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.api = api
        self.ttl_seconds = ttl_seconds
        self.clock = clock or time.time
        self.cache: dict[str, tuple[float, float]] = {}

    def get_temperature(self, city: str) -> float:
        """Return temperature for city using cache when it is still valid.

        Raises:
            ValueError: if city is empty.
            RuntimeError: if the external API fails.
        """
        normalized_city = city.strip()
        if not normalized_city:
            raise ValueError("City must not be empty")

        now = self.clock()
        if normalized_city in self.cache:
            cached_temperature, cached_at = self.cache[normalized_city]
            if now - cached_at < self.ttl_seconds:
                return cached_temperature
            del self.cache[normalized_city]

        try:
            temperature = self.api.get_temperature(normalized_city)
        except Exception as exc:
            raise RuntimeError(f"Weather API error for {normalized_city}: {exc}") from exc

        self.cache[normalized_city] = (temperature, now)
        return temperature

    def clear_cache(self) -> None:
        """Clear all cached temperatures."""
        self.cache.clear()
