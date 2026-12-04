"""MUFAP (Mutual Funds Association of Pakistan) Data Provider.

Fetches Net Asset Value (NAV) for mutual funds from MUFAP official sources.
"""

import re
import requests
from bs4 import BeautifulSoup
from decimal import Decimal
from datetime import date, time
from typing import Dict, List, Optional

from .base import MarketDataProviderBase, PriceQuote, ProviderError


class MUFAPDataProvider(MarketDataProviderBase):
    """Provider for Mutual Fund NAVs from MUFAP.

    Data Sources:
    1. MUFAP Official Website (mufap.com.pk) - Official NAV
    2. Individual AMC websites as fallback
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="MUFAP",
            base_url="https://www.mufap.com.pk",
            timeout=kwargs.get("timeout", 30),
            rate_limit=kwargs.get("rate_limit", 30),
            configuration=kwargs.get("configuration", {})
        )
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def validate_identifier(self, identifier: str) -> bool:
        """Validate MUFAP fund code format."""
        if not identifier:
            return False
        # MUFAP codes are typically alphanumeric with hyphens
        return bool(re.match(r'^[A-Z0-9\-]{2,50}$', identifier.upper()))

    def fetch_price(self, fund_code: str) -> PriceQuote:
        """Fetch current NAV for a mutual fund."""
        fund_code = fund_code.upper().strip()
        if not self.validate_identifier(fund_code):
            raise ProviderError(f"Invalid MUFAP fund code: {fund_code}", provider=self.name)

        # Try MUFAP official site
        quote = self._fetch_from_mufap(fund_code)
        if quote:
            return quote

        # Fallback: try AMC website if configured
        amc_url = self.configuration.get("amc_fallback_url", "")
        if amc_url:
            quote = self._fetch_from_amc(fund_code, amc_url)
            if quote:
                return quote

        raise ProviderError(f"All MUFAP sources failed for {fund_code}", provider=self.name)

    def fetch_batch(self, fund_codes: List[str]) -> Dict[str, PriceQuote]:
        """Fetch NAVs for multiple funds."""
        results = {}
        for fund_code in fund_codes:
            try:
                results[fund_code] = self.fetch_price(fund_code)
            except ProviderError:
                results[fund_code] = None
        return results

    def _fetch_from_mufap(self, fund_code: str) -> Optional[PriceQuote]:
        """Fetch from MUFAP official NAV page."""
        try:
            # MUFAP daily NAV page
            url = f"{self.base_url}/daily-nav/"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.text, "html.parser")

            # Find table with fund data
            tables = soup.find_all("table")
            for table in tables:
                rows = table.find_all("tr")
                for row in rows:
                    cells = row.find_all(["td", "th"])
                    cell_texts = [cell.get_text().strip() for cell in cells]

                    # Look for fund code in any cell
                    for i, text in enumerate(cell_texts):
                        if fund_code in text.upper():
                            # NAV is typically in adjacent column
                            nav_idx = i + 1
                            if nav_idx < len(cell_texts):
                                nav_text = cell_texts[nav_idx]
                                # Clean and parse NAV
                                nav_clean = nav_text.replace(",", "").replace("PKR", "").strip()
                                try:
                                    nav = Decimal(nav_clean)
                                    return PriceQuote(
                                        price=nav,
                                        currency="PKR",
                                        unit="per unit",
                                        source="api",
                                        is_verified=True,
                                        raw_data={"source": "mufap", "fund_code": fund_code}
                                    )
                                except:
                                    pass
            return None

        except Exception as e:
            raise ProviderError(f"MUFAP fetch failed for {fund_code}: {e}", provider=self.name)

    def _fetch_from_amc(self, fund_code: str, amc_url: str) -> Optional[PriceQuote]:
        """Fallback: Fetch from AMC website."""
        try:
            response = self.session.get(amc_url, timeout=self.timeout)
            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.text, "html.parser")

            # Generic search for fund code and NAV
            text = soup.get_text()
            # Look for pattern like "FundCode: NAV"
            pattern = rf'{fund_code}.*?([\d,]+\.?\d*)'
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                nav = Decimal(match.group(1).replace(",", ""))
                return PriceQuote(
                    price=nav,
                    currency="PKR",
                    unit="per unit",
                    source="api",
                    is_verified=False,
                    raw_data={"source": "amc_fallback", "fund_code": fund_code}
                )
            return None

        except Exception as e:
            raise ProviderError(f"AMC fallback failed for {fund_code}: {e}", provider=self.name)