"""Government Bonds & Fixed Income Data Provider.

Fetches T-Bills, PIBs, and Sukuk rates from SBP (State Bank of Pakistan) and FMAP.
"""

import re
import requests
from bs4 import BeautifulSoup
from decimal import Decimal
from datetime import date, time
from typing import Dict, List, Optional

from .base import MarketDataProviderBase, PriceQuote, ProviderError


class BondsDataProvider(MarketDataProviderBase):
    """Provider for Pakistan Government Securities prices.

    Data Sources:
    1. SBP (State Bank of Pakistan) - Official auction results & secondary market
    2. FMAP (Financial Market Association of Pakistan) - Market conventions
    3. NBP / PSX for listed bonds
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="SBP/FMAP Bonds",
            base_url="https://www.sbp.org.pk",
            timeout=kwargs.get("timeout", 30),
            rate_limit=kwargs.get("rate_limit", 30),
            configuration=kwargs.get("configuration", {})
        )
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def validate_identifier(self, identifier: str) -> bool:
        """Validate bond identifier (ISIN or descriptive)."""
        if not identifier:
            return False
        # ISIN format: PK + 10 alphanumeric
        if re.match(r'^PK[A-Z0-9]{10}$', identifier):
            return True
        # Descriptive: "T-BILL 3M", "PIB 5Y", "SUKUK 10Y"
        return bool(re.match(r'^(T-BILL|PIB|SUKUK)\s+\d+[MY]', identifier.upper()))

    def fetch_price(self, identifier: str) -> PriceQuote:
        """Fetch current price/yield for a government security."""
        identifier = identifier.upper().strip()
        if not self.validate_identifier(identifier):
            raise ProviderError(f"Invalid bond identifier: {identifier}", provider=self.name)

        # Try SBP auction results / secondary market
        quote = self._fetch_from_sbp(identifier)
        if quote:
            return quote

        raise ProviderError(f"All bond sources failed for {identifier}", provider=self.name)

    def fetch_batch(self, identifiers: List[str]) -> Dict[str, PriceQuote]:
        """Fetch prices for multiple bonds."""
        results = {}
        for ident in identifiers:
            try:
                results[ident] = self.fetch_price(ident)
            except ProviderError:
                results[ident] = None
        return results

    def _fetch_from_sbp(self, identifier: str) -> Optional[PriceQuote]:
        """Fetch from SBP government securities data."""
        try:
            # SBP auction results page
            url = f"{self.base_url}/ecodata/auction_results.pdf"  # PDF
            # Alternative: SBP secondary market yields page
            url = f"{self.base_url}/ecodata/yields.htm"

            response = self.session.get(url, timeout=self.timeout)
            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.text, "html.parser")

            # Parse yield tables
            tables = soup.find_all("table")
            for table in tables:
                rows = table.find_all("tr")
                for row in rows:
                    cells = row.find_all(["td", "th"])
                    cell_texts = [cell.get_text().strip() for cell in cells]

                    # Match identifier
                    for i, text in enumerate(cell_texts):
                        if identifier in text:
                            # Yield/Price typically in adjacent columns
                            # SBP usually shows: Tenor, Coupon, Yield, Price
                            for j in range(i + 1, min(i + 4, len(cell_texts))):
                                val_text = cell_texts[j].replace(",", "").replace("%", "")
                                try:
                                    value = Decimal(val_text)
                                    # Determine if this is yield or price
                                    # Yield typically < 30, Price typically around 100
                                    if value < 30:
                                        # This is yield - convert to price
                                        # For simplicity, return yield as price with special unit
                                        return PriceQuote(
                                            price=value,
                                            currency="PKR",
                                            unit="yield %",
                                            yield_to_maturity=value,
                                            source="api",
                                            is_verified=True,
                                            raw_data={"source": "sbp", "identifier": identifier}
                                        )
                                    else:
                                        # This is price as % of face value
                                        return PriceQuote(
                                            price=value,
                                            currency="PKR",
                                            unit="% of face value",
                                            source="api",
                                            is_verified=True,
                                            raw_data={"source": "sbp", "identifier": identifier}
                                        )
                                except:
                                    continue
            return None

        except Exception as e:
            raise ProviderError(f"SBP Bonds fetch failed for {identifier}: {e}", provider=self.name)

    def fetch_tbill_rates(self) -> Dict[str, PriceQuote]:
        """Fetch current T-Bill rates for all tenors (3M, 6M, 12M)."""
        tenors = ["T-BILL 3M", "T-BILL 6M", "T-BILL 12M"]
        return self.fetch_batch(tenors)

    def fetch_pib_rates(self) -> Dict[str, PriceQuote]:
        """Fetch current PIB rates for all tenors (3Y, 5Y, 10Y, etc.)."""
        tenors = ["PIB 3Y", "PIB 5Y", "PIB 10Y", "PIB 15Y", "PIB 20Y"]
        return self.fetch_batch(tenors)

    def fetch_sukuk_rates(self) -> Dict[str, PriceQuote]:
        """Fetch current Sukuk rates."""
        tenors = ["SUKUK 5Y", "SUKUK 10Y"]
        return self.fetch_batch(tenors)