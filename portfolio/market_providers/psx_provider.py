"""PSX (Pakistan Stock Exchange) Data Provider.

Fetches live/near-real-time stock prices from PSX official sources.
Uses DPS (Data Portal System) or Capital Stake as data sources.
"""

import re
import requests
from bs4 import BeautifulSoup
from decimal import Decimal
from datetime import date, time
from typing import Dict, List, Optional

from .base import MarketDataProviderBase, PriceQuote, ProviderError


class PSXDataProvider(MarketDataProviderBase):
    """Provider for PSX stock prices.

    Data Sources (in priority order):
    1. PSX DPS (Data Portal System) - Official
    2. Capital Stake - Popular financial portal
    3. PSX Market Watch - Alternative
    """

    def __init__(self, **kwargs):
        super().__init__(
            name="PSX",
            base_url="https://dps.psx.com.pk",
            timeout=kwargs.get("timeout", 30),
            rate_limit=kwargs.get("rate_limit", 60),
            configuration=kwargs.get("configuration", {})
        )
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def validate_identifier(self, identifier: str) -> bool:
        """Validate PSX ticker format (e.g., ENGRO, OGDC, HBL)."""
        if not identifier:
            return False
        # PSX tickers: 2-5 uppercase letters, sometimes with digits
        return bool(re.match(r'^[A-Z]{2,5}\d?$', identifier.upper()))

    def fetch_price(self, ticker: str) -> PriceQuote:
        """Fetch current price for a single PSX ticker."""
        ticker = ticker.upper().strip()
        if not self.validate_identifier(ticker):
            raise ProviderError(f"Invalid PSX ticker format: {ticker}", provider=self.name)

        # Try primary source (PSX DPS)
        quote = self._fetch_from_dps(ticker)
        if quote:
            return quote

        # Fallback to Capital Stake
        quote = self._fetch_from_capital_stake(ticker)
        if quote:
            return quote

        raise ProviderError(f"All PSX sources failed for {ticker}", provider=self.name)

    def fetch_batch(self, tickers: List[str]) -> Dict[str, PriceQuote]:
        """Fetch prices for multiple tickers (batch optimization)."""
        results = {}
        for ticker in tickers:
            try:
                results[ticker] = self.fetch_price(ticker)
            except ProviderError as e:
                # Log but continue with other tickers
                results[ticker] = None
        return results

    def _fetch_from_dps(self, ticker: str) -> Optional[PriceQuote]:
        """Fetch from PSX DPS (Data Portal System)."""
        try:
            url = f"{self.base_url}/company/{ticker}"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.text, "html.parser")

            # Try multiple selectors for price
            price_selectors = [
                'div.quote__close',
                'span.price',
                'div.current-price',
                'span#current_price',
            ]

            price_text = None
            for selector in price_selectors:
                elem = soup.select_one(selector)
                if elem:
                    price_text = elem.get_text().strip()
                    break

            if not price_text:
                # Try to find in script tags or data attributes
                scripts = soup.find_all('script')
                for script in scripts:
                    if script.string and 'currentPrice' in script.string:
                        match = re.search(r'currentPrice["\s:]+([\d,]+\.?\d*)', script.string)
                        if match:
                            price_text = match.group(1)
                            break

            if not price_text:
                return None

            # Parse price - handle potential parsing errors
            # Clean price text: remove currency symbols, commas, spaces
            clean_price = price_text.replace(",", "").replace("Rs.", "").replace("Rs", "").replace("PKR", "").strip()
            try:
                price = Decimal(clean_price)
            except Exception as e:
                raise ProviderError(f"Failed to parse price '{price_text}' (cleaned: '{clean_price}') for {ticker}: {e}", provider=self.name)

            change = None
            change_pct = None

            # Try to extract change
            change_elem = soup.select_one('div.quote__change, span.change')
            if change_elem:
                change_text = change_elem.get_text().strip()
                # Parse "▲ 2.50 (1.25%)" format
                match = re.search(r'([▲▼+-]?)\s*([\d,]+\.?\d*)\s*\(([\d.-]+)%?\)', change_text)
                if match:
                    try:
                        direction = match.group(1)
                        change = Decimal(match.group(2).replace(",", ""))
                        change_pct = Decimal(match.group(3))
                        if direction in ['▼', '-']:
                            change = -change
                            change_pct = -change_pct
                    except Exception:
                        pass  # Ignore change parsing errors

            return PriceQuote(
                price=price,
                currency="PKR",
                unit="per share",
                change_absolute=change,
                change_percent=change_pct,
                source="api",
                is_verified=True,
                raw_data={"source": "psx_dps", "ticker": ticker}
            )

        except ProviderError:
            raise
        except Exception as e:
            raise ProviderError(f"DPS fetch failed for {ticker}: {e}", provider=self.name)

    def _fetch_from_capital_stake(self, ticker: str) -> Optional[PriceQuote]:
        """Fallback: Fetch from Capital Stake."""
        try:
            url = f"https://capitalstake.com/stock/{ticker}"
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.text, "html.parser")

            # Capital Stake price selectors
            price_elem = soup.select_one('span.current-price, div.price-current, h2.price')
            if not price_elem:
                return None

            price_text = price_elem.get_text().strip()
            price = Decimal(price_text.replace(",", "").replace("PKR", "").strip())

            return PriceQuote(
                price=price,
                currency="PKR",
                unit="per share",
                source="api",
                is_verified=False,
                raw_data={"source": "capital_stake", "ticker": ticker}
            )

        except Exception as e:
            raise ProviderError(f"Capital Stake fetch failed for {ticker}: {e}", provider=self.name)