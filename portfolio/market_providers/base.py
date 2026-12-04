"""Base classes for market data providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from datetime import date, time
from typing import Optional, List, Dict, Any
import logging
import os

logger = logging.getLogger(__name__)


@dataclass
class PriceQuote:
    """Standardized price quote from a market data provider."""
    price: Decimal
    currency: str = "PKR"
    unit: str = ""  # e.g., "per share", "per unit", "per tola", "per gram"
    change_absolute: Optional[Decimal] = None
    change_percent: Optional[Decimal] = None
    volume: Optional[Decimal] = None
    market_cap: Optional[Decimal] = None
    # For bonds/fixed income
    yield_to_maturity: Optional[Decimal] = None
    accrued_interest: Optional[Decimal] = None
    # Metadata
    snapshot_date: date = None
    snapshot_time: time = None
    source: str = "api"
    raw_data: Optional[Dict[str, Any]] = None
    is_verified: bool = False

    def __post_init__(self):
        if self.snapshot_date is None:
            self.snapshot_date = date.today()
        if self.snapshot_time is None:
            self.snapshot_time = time(0, 0)
        if self.raw_data is None:
            self.raw_data = {}


class ProviderError(Exception):
    """Custom exception for provider errors."""
    def __init__(self, message: str, provider: str = "", recoverable: bool = True):
        self.provider = provider
        self.recoverable = recoverable
        super().__init__(message)


class MarketDataProviderBase(ABC):
    """Abstract base class for all market data providers.

    Each provider must implement:
    - fetch_price(): Get current price for a single asset
    - fetch_batch(): Get prices for multiple assets (optimized)
    - validate_identifier(): Validate if asset identifier is supported
    """

    def __init__(
        self,
        name: str,
        base_url: str = "",
        api_key: str = "",
        timeout: int = 30,
        rate_limit: int = 60,
        configuration: Optional[Dict[str, Any]] = None
    ):
        self.name = name
        self.base_url = base_url
        self.api_key = api_key
        self.timeout = timeout
        self.rate_limit = rate_limit
        self.configuration = configuration or {}

    @abstractmethod
    def fetch_price(self, identifier: str) -> PriceQuote:
        """Fetch current market price for a single asset identifier.

        Args:
            identifier: Provider-specific identifier (ticker, fund code, etc.)

        Returns:
            PriceQuote with current market data

        Raises:
            ProviderError: If fetch fails
        """
        pass

    @abstractmethod
    def fetch_batch(self, identifiers: List[str]) -> Dict[str, PriceQuote]:
        """Fetch prices for multiple assets (more efficient than individual calls).

        Args:
            identifiers: List of provider-specific identifiers

        Returns:
            Dict mapping identifier -> PriceQuote (missing = failed)
        """
        pass

    @abstractmethod
    def validate_identifier(self, identifier: str) -> bool:
        """Check if this provider supports the given identifier format.

        Args:
            identifier: Asset identifier to validate

        Returns:
            True if provider can potentially fetch this identifier
        """
        pass

    def get_api_key(self, env_var: str = "") -> str:
        """Get API key from environment variable or config."""
        if env_var:
            return os.environ.get(env_var, "")
        return self.api_key

    def handle_error(self, error: Exception, identifier: str = "") -> ProviderError:
        """Standardize error handling."""
        msg = f"[{self.name}] Error fetching {identifier}: {str(error)}"
        logger.warning(msg)
        return ProviderError(msg, provider=self.name, recoverable=True)

    def __repr__(self):
        return f"<{self.__class__.__name__} name='{self.name}'>"