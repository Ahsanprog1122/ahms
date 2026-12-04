"""Forex (Foreign Exchange) Data Provider.

Fetches currency exchange rates from State Bank of Pakistan (SBP).
"""

import requests
from decimal import Decimal
from datetime import date, time
from typing import Dict, List, Optional

from .base import MarketDataProviderBase, PriceQuote, ProviderError


class ForexDataProvider(MarketDataProviderBase):
    """Provider for PKR exchange rates from State Bank of Pakistan.

    Data Sources:
    1. SBP Official Exchange Rates (sbp.org.pk)
    2. SBP API endpoints if available
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="SBP Forex",
            base_url="https://www.sbp.org.pk",
            timeout=kwargs.get("timeout", 30),
            rate_limit=kwargs.get("rate_limit", 60),
            configuration=kwargs.get("configuration", {})
        )
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

        # Major currency pairs for Pakistan
        self.supported_pairs = [
            "USD/PKR", "EUR/PKR", "GBP/PKR", "AED/PKR", "SAR/PKR",
            "CNY/PKR", "JPY/PKR", "CAD/PKR", "AUD/PKR", "CHF/PKR"
        ]

    def validate_identifier(self, identifier: str) -> bool:
        """Validate forex pair format (e.g., USD/PKR)."""
        if not identifier:
            return False
        return identifier.upper() in [p.upper() for p in self.supported_pairs]

    def fetch_price(self, pair: str) -> PriceQuote:
        """Fetch current exchange rate for a currency pair."""
        pair = pair.upper().strip()
        if not self.validate_identifier(pair):
            raise ProviderError(f"Unsupported currency pair: {pair}", provider=self.name)

        quote = self._fetch_from_sbp(pair)
        if quote:
            return quote

        raise ProviderError(f"SBP Forex fetch failed for {pair}", provider=self.name)

    def fetch_batch(self, pairs: List[str]) -> Dict[str, PriceQuote]:
        """Fetch rates for multiple currency pairs."""
        results = {}
        for pair in pairs:
            try:
                results[pair] = self.fetch_price(pair)
            except ProviderError:
                results[pair] = None
        return results

    def _fetch_from_sbp(self, pair: str) -> Optional[PriceQuote]:
        """Fetch from SBP official exchange rates page."""
        try:
            # SBP daily exchange rates
            url = f"{self.base_url}/ecodata/rates.pdf"  # PDF - not easily parseable
            # Alternative: SBP API or HTML page
            url = f"{self.base_url}/exchange-rates/"

            response = self.session.get(url, timeout=self.timeout)
            if response.status_code != 200:
                return None

            # Parse HTML table for exchange rates
            # SBP typically publishes buying/selling rates
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.text, "html.parser")

            # Look for exchange rate tables
            tables = soup.find_all("table")
            for table in tables:
                rows = table.find_all("tr")
                for row in rows:
                    cells = row.find_all(["td", "th"])
                    cell_texts = [cell.get_text().strip() for cell in cells]

                    # Search for currency pair
                    for i, text in enumerate(cell_texts):
                        if pair.replace("/", "") in text.replace("/", "").replace(" ", ""):
                            # Rate typically in next column (buying/selling)
                            for j in range(i + 1, min(i + 3, len(cell_texts))):
                                rate_text = cell_texts[j].replace(",", "")
                                try:
                                    rate = Decimal(rate_text)
                                    return PriceQuote(
                                        price=rate,
                                        currency="PKR",
                                        unit=f"per {pair.split('/')[0]}",
                                        source="api",
                                        is_verified=True,
                                        raw_data={"source": "sbp", "pair": pair}
                                    )
                                except:
                                    continue

            return None

        except Exception as e:
            raise ProviderError(f"SBP Forex fetch failed for {pair}: {e}", provider=self.name)

    def fetch_all_rates(self) -> Dict[str, PriceQuote]:
        """Fetch all supported currency pairs."""
        return self.fetch_batch(self.supported_pairs)