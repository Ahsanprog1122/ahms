"""Gold & Precious Metals Data Provider.

Fetches gold/silver rates from APGJSA (All Pakistan Gems & Jewellers Association)
and local Sarafa market sources.
"""

import re
import requests
from bs4 import BeautifulSoup
from decimal import Decimal
from datetime import date, time
from typing import Dict, List, Optional

from .base import MarketDataProviderBase, PriceQuote, ProviderError


class GoldDataProvider(MarketDataProviderBase):
    """Provider for Gold & Silver rates in Pakistan.

    Data Sources:
    1. APGJSA Official rates (All Pakistan Gems & Jewellers Association)
    2. Local Sarafa market rates (Karachi, Lahore, etc.)
    3. Gold.pk / Pakistan gold rate websites
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="APGJSA/Sarafa",
            base_url="https://www.gold.pk",
            timeout=kwargs.get("timeout", 30),
            rate_limit=kwargs.get("rate_limit", 20),
            configuration=kwargs.get("configuration", {})
        )
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def validate_identifier(self, identifier: str) -> bool:
        """Validate gold identifier (unit type)."""
        if not identifier:
            return False
        valid_units = ["tola", "gram", "ounce", "10gram", "10gram_24k", "10gram_22k"]
        return identifier.lower() in valid_units

    def fetch_price(self, identifier: str) -> PriceQuote:
        """Fetch current gold rate for specified unit.

        identifier: "tola", "gram", "ounce", "10gram_24k", "10gram_22k"
        """
        identifier = identifier.lower().strip()
        if not self.validate_identifier(identifier):
            raise ProviderError(f"Invalid gold unit: {identifier}", provider=self.name)

        # Try primary source (gold.pk or similar)
        quote = self._fetch_from_gold_pk(identifier)
        if quote:
            return quote

        # Fallback to Sarafa rates
        quote = self._fetch_from_sarafa(identifier)
        if quote:
            return quote

        raise ProviderError(f"All gold sources failed for {identifier}", provider=self.name)

    def fetch_batch(self, identifiers: List[str]) -> Dict[str, PriceQuote]:
        """Fetch rates for multiple gold units."""
        results = {}
        for ident in identifiers:
            try:
                results[ident] = self.fetch_price(ident)
            except ProviderError:
                results[ident] = None
        return results

    def _fetch_from_gold_pk(self, unit: str) -> Optional[PriceQuote]:
        """Fetch from gold.pk or similar Pakistani gold rate site."""
        try:
            response = self.session.get(self.base_url, timeout=self.timeout)
            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.text, "html.parser")

            # Look for rate tables
            tables = soup.find_all("table")
            for table in tables:
                rows = table.find_all("tr")
                for row in rows:
                    cells = row.find_all(["td", "th"])
                    cell_texts = [cell.get_text().strip().lower() for cell in cells]

                    # Match unit type
                    for i, text in enumerate(cell_texts):
                        if unit in text or text in unit:
                            # Rate typically in next cell
                            rate_idx = i + 1
                            if rate_idx < len(cell_texts):
                                rate_text = cell_texts[rate_idx]
                                rate_clean = rate_text.replace(",", "").replace("PKR", "").replace("Rs", "").strip()
                                try:
                                    rate = Decimal(rate_clean)
                                    return PriceQuote(
                                        price=rate,
                                        currency="PKR",
                                        unit=f"per {unit}",
                                        source="api",
                                        is_verified=True,
                                        raw_data={"source": "gold.pk", "unit": unit}
                                    )
                                except:
                                    pass
            return None

        except Exception as e:
            raise ProviderError(f"Gold.pk fetch failed for {unit}: {e}", provider=self.name)

    def _fetch_from_sarafa(self, unit: str) -> Optional[PriceQuote]:
        """Fallback: Fetch from Sarafa market rates."""
        try:
            # Try APGJSA or Sarafa site
            sarafa_urls = [
                "https://apgsa.org.pk/rates",
                "https://www.sarafa.com.pk/rates",
            ]

            for url in sarafa_urls:
                try:
                    response = self.session.get(url, timeout=self.timeout)
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.text, "html.parser")
                        text = soup.get_text()

                        # Look for gold rates in text
                        patterns = {
                            "tola": r'24\s*K\s*[Gg]old.*?([\d,]+\.?\d*)',
                            "10gram_24k": r'10\s*gram.*?24\s*K.*?([\d,]+\.?\d*)',
                            "10gram_22k": r'10\s*gram.*?22\s*K.*?([\d,]+\.?\d*)',
                            "gram": r'per\s*gram.*?([\d,]+\.?\d*)',
                        }

                        pattern = patterns.get(unit, r'([\d,]+\.?\d*)')
                        match = re.search(pattern, text, re.IGNORECASE)
                        if match:
                            rate = Decimal(match.group(1).replace(",", ""))
                            return PriceQuote(
                                price=rate,
                                currency="PKR",
                                unit=f"per {unit}",
                                source="api",
                                is_verified=False,
                                raw_data={"source": "sarafa_fallback", "unit": unit}
                            )
                except:
                    continue

            return None

        except Exception as e:
            raise ProviderError(f"Sarafa fetch failed for {unit}: {e}", provider=self.name)

    def get_all_rates(self) -> Dict[str, PriceQuote]:
        """Fetch all available gold rates at once."""
        units = ["tola", "gram", "10gram_24k", "10gram_22k"]
        return self.fetch_batch(units)