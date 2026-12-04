"""Market Data Synchronization Service.

Centralized service for fetching market prices from multiple providers,
with fallback chains, caching, and audit logging.
"""

import logging
from decimal import Decimal
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple

from django.utils import timezone
from django.db import transaction

from portfolio.models import Asset, Portfolio, AssetValuation, PriceAlert
from portfolio.market_providers import (
    PSXDataProvider,
    MUFAPDataProvider,
    GoldDataProvider,
    ForexDataProvider,
    BondsDataProvider,
    RealEstateDataProvider,
    ManualDataProvider,
    PriceQuote,
    ProviderError,
)

logger = logging.getLogger(__name__)


class MarketDataService:
    """Centralized market data synchronization service.

    Features:
    - Multi-provider fallback chains per asset type
    - Append-only price history (never overwrites)
    - Scheduled sync with rate limiting
    - Alert generation for significant changes
    - Audit logging via SyncJobLog
    """

    def __init__(self):
        # Initialize all providers
        self.providers = {
            "psx": PSXDataProvider(),
            "mufap": MUFAPDataProvider(),
            "gold": GoldDataProvider(),
            "forex": ForexDataProvider(),
            "bonds": BondsDataProvider(),
            "real_estate": RealEstateDataProvider(),
            "manual": ManualDataProvider(),
        }

        # Provider priority chains per asset type
        self.provider_chains = {
            "stock": ["psx"],
            "fund": ["mufap"],
            "gold": ["gold"],
            "cash": ["forex"],
            "bond": ["bonds"],
            "real_estate": ["real_estate"],
            "vehicle": ["manual"],
            "other_physical": ["manual"],
        }

    def get_provider_for_asset(self, asset: Asset) -> Tuple[str, Optional[object]]:
        """Determine the best provider for an asset based on its type."""
        asset_type = self._get_asset_type(asset)
        chain = self.provider_chains.get(asset_type, ["manual"])

        for provider_key in chain:
            provider = self.providers.get(provider_key)
            if provider:
                return provider_key, provider

        return "manual", self.providers.get("manual")

    def _get_asset_type(self, asset: Asset) -> str:
        """Determine asset type from Django model inheritance or category."""
        if hasattr(asset, "stock"):
            return "stock"
        elif hasattr(asset, "fund"):
            return "fund"
        elif hasattr(asset, "gold"):
            return "gold"
        elif hasattr(asset, "cashaccount"):
            return "cash"
        elif hasattr(asset, "bond"):
            return "bond"
        elif hasattr(asset, "realestate"):
            return "real_estate"
        elif hasattr(asset, "vehicle"):
            return "vehicle"
        # Fallback to category field
        if asset.category == Asset.Category.VEHICLES:
            return "vehicle"
        elif asset.category == Asset.Category.REAL_ESTATE:
            return "real_estate"
        elif asset.category == Asset.Category.GOLD:
            return "gold"
        elif asset.category == Asset.Category.CASH:
            return "cash"
        elif asset.category == Asset.Category.BONDS:
            return "bond"
        elif asset.category == Asset.Category.FUNDS:
            return "fund"
        elif asset.category == Asset.Category.STOCKS:
            return "stock"
        return "other_physical"

    def get_market_identifier(self, asset: Asset) -> Optional[str]:
        """Get the market identifier (ticker, fund code, etc.) for an asset.

        Priority: AssetPriceMapping fields -> model fields -> defaults
        """
        # Try to get from AssetPriceMapping first
        price_mapping = getattr(asset, 'price_mapping', None)

        if hasattr(asset, "stock"):
            if price_mapping and price_mapping.psx_ticker:
                return price_mapping.psx_ticker
            return asset.stock.ticker if asset.stock.ticker else None

        if hasattr(asset, "fund"):
            if price_mapping and price_mapping.mufap_fund_code:
                return price_mapping.mufap_fund_code
            return asset.fund.fund_code if asset.fund.fund_code else None

        if hasattr(asset, "gold"):
            if price_mapping and price_mapping.gold_unit_type:
                return price_mapping.gold_unit_type
            return asset.gold.unit_type if hasattr(asset.gold, "unit_type") and asset.gold.unit_type else "tola"

        if hasattr(asset, "cashaccount"):
            if price_mapping and price_mapping.forex_pair:
                return price_mapping.forex_pair
            # Default to USD/PKR for foreign currency accounts
            return "USD/PKR"

        if hasattr(asset, "bond"):
            if price_mapping and price_mapping.bond_isin:
                return price_mapping.bond_isin
            if price_mapping and price_mapping.bond_descriptive_code:
                return price_mapping.bond_descriptive_code
            return None

        if hasattr(asset, "realestate"):
            if price_mapping and price_mapping.fbr_property_ref:
                return price_mapping.fbr_property_ref
            if price_mapping and price_mapping.dc_city and price_mapping.dc_area:
                return f"DC:{price_mapping.dc_city}:{price_mapping.dc_area}"
            # Fallback to model fields
            if asset.realestate.location:
                # Try to parse city/area from location
                return f"DC:LAHORE:{asset.realestate.location.split(',')[0].strip().replace(' ', '_').upper()}"
            return None

        # For vehicle and other physical assets (no dedicated models)
        if price_mapping and price_mapping.manual_identifier:
            return price_mapping.manual_identifier

        # Try to construct from name for vehicles
        if asset.category == 'vehicles':
            # Format: VEHICLE_CAR:MAKE_MODEL_YEAR
            name_parts = asset.name.upper().replace(' ', '_')
            return f"VEHICLE_CAR:{name_parts}"

        return None

    def fetch_price_for_asset(self, asset: Asset) -> Optional[PriceQuote]:
        """Fetch current market price for a single asset using provider chain.

        Falls back to the latest manual valuation (AssetValuation) when all
        providers fail, so portfolios still carry a defensible value and the
        price is flagged as stale.
        """
        provider_key, provider = self.get_provider_for_asset(asset)
        identifier = self.get_market_identifier(asset)

        if not identifier:
            logger.warning(f"No market identifier for asset {asset.id} ({asset.name})")
            return self._stale_fallback_quote(asset)

        try:
            # Validate identifier for this provider
            if not provider.validate_identifier(identifier):
                logger.warning(f"Invalid identifier {identifier} for provider {provider_key}")

            quote = provider.fetch_price(identifier)
            quote.raw_data = quote.raw_data or {}
            quote.raw_data["provider_used"] = provider_key
            quote.raw_data["asset_id"] = asset.id
            return quote

        except ProviderError as e:
            logger.warning(f"Provider {provider_key} failed for {asset.name}: {e}")
            return self._stale_fallback_quote(asset)
        except Exception as e:
            logger.error(f"Unexpected error fetching price for {asset.name}: {e}")
            return self._stale_fallback_quote(asset)

    def _stale_fallback_quote(self, asset: Asset) -> Optional[PriceQuote]:
        """Build a stale-marked quote from the latest known valuation.

        Used when live providers are unreachable. The unit price equals the
        latest total valuation divided by quantity, so downstream P/L math
        stays consistent. Returns None if there is no prior valuation either.
        """
        latest = asset.get_latest_valuation()
        if not latest or latest.value <= 0:
            return None

        quantity = asset.quantity if asset.quantity else Decimal("1")
        unit_price = (latest.value / quantity).quantize(Decimal("0.0001"))

        return PriceQuote(
            price=unit_price,
            currency="PKR",
            unit="per unit (stale)",
            source="manual",
            is_verified=False,
            raw_data={
                "provider_used": "stale_fallback",
                "asset_id": asset.id,
                "fallback_reason": "All live providers failed; using latest known valuation",
                "last_valuation_date": str(latest.valuation_date),
                "stale": True,
            },
        )

    def fetch_batch_for_portfolio(self, portfolio: Portfolio) -> Dict[int, Optional[PriceQuote]]:
        """Fetch prices for all assets in a portfolio."""
        results = {}
        for asset in portfolio.assets.all():
            results[asset.id] = self.fetch_price_for_asset(asset)
        return results

    @transaction.atomic
    def sync_portfolio_prices(self, portfolio: Portfolio, job_log=None) -> dict:
        """Synchronize all portfolio asset prices and record valuation history.

        Returns:
            dict with keys: synced_count, failed_count, alerts_generated, errors
        """
        synced_count = 0
        failed_count = 0
        alerts_generated = 0
        errors = []

        # Calculate portfolio total value for DailyPortfolioValuation
        portfolio_total_value = Decimal("0")
        asset_valuations = {}

        for asset in portfolio.assets.all():
            try:
                quote = self.fetch_price_for_asset(asset)
                if quote:
                    # Record price snapshot (append-only)
                    self._record_price_snapshot(asset, quote)

                    # Calculate current valuation
                    current_value = quote.price * asset.quantity
                    asset_valuations[asset.id] = current_value
                    portfolio_total_value += current_value
                    self._record_valuation(asset, current_value, quote)

                    # Check for alerts
                    new_alerts = self._check_alerts(asset, quote, current_value)
                    alerts_generated += len(new_alerts)

                    synced_count += 1
                    # Update the asset's latest_price/latest_nav field
                    self._update_asset_latest_price(asset, quote)
                else:
                    failed_count += 1
                    errors.append(f"{asset.name}: No price available")

            except Exception as e:
                failed_count += 1
                error_msg = f"{asset.name}: {str(e)}"
                errors.append(error_msg)
                logger.error(f"Sync failed for asset {asset.id}: {e}")

        # Create or update DailyPortfolioValuation
        self._record_portfolio_valuation(portfolio, portfolio_total_value, asset_valuations)

        # Update job log if provided
        if job_log:
            job_log.assets_synced = synced_count
            job_log.assets_failed = failed_count
            job_log.alerts_generated = alerts_generated
            job_log.errors = "\n".join(errors) if errors else ""
            job_log.completed_at = timezone.now()
            job_log.status = "completed" if failed_count == 0 else "partial"
            job_log.save()

        return {
            "synced_assets": synced_count,
            "failed_assets": failed_count,
            "alerts_generated": alerts_generated,
            "errors": errors,
            "timestamp": str(timezone.now()),
        }

    def _record_price_snapshot(self, asset: Asset, quote: PriceQuote) -> None:
        """Record a price snapshot (append-only, never overwrite)."""
        from portfolio.models import MarketPriceSnapshot, AssetPriceMapping, MarketDataProvider
        from django.utils import timezone

        # Get or create asset price mapping
        price_mapping, _ = AssetPriceMapping.objects.get_or_create(asset=asset)

        # Get or create provider record
        provider_name = quote.raw_data.get("provider_used", "unknown") if quote.raw_data else "unknown"
        provider, _ = MarketDataProvider.objects.get_or_create(
            provider_type=provider_name,
            defaults={
                "name": provider_name.title(),
                "base_url": "",
                "is_active": True,
            }
        )

        MarketPriceSnapshot.objects.create(
            provider=provider,
            asset_mapping=price_mapping,
            asset=asset,
            price=quote.price,
            price_currency=quote.currency,
            price_unit=quote.unit,
            source=quote.source,
            is_verified=quote.is_verified,
            raw_response=quote.raw_data or {},
            change_absolute=quote.change_absolute,
            change_percent=quote.change_percent,
            yield_to_maturity=quote.yield_to_maturity,
            snapshot_date=timezone.now().date(),
            snapshot_time=timezone.now().time(),
        )

    def _record_valuation(self, asset: Asset, value: Decimal, quote: PriceQuote) -> None:
        """Record daily asset valuation."""
        today = date.today()

        # Use update_or_create for daily valuation (one per day per asset)
        # AssetValuation model doesn't have price_per_unit field - use existing fields
        AssetValuation.objects.update_or_create(
            asset=asset,
            valuation_date=today,
            defaults={
                "value": value,
                "source": f"{quote.source} ({quote.raw_data.get('provider_used', 'unknown')})",
                "notes": f"Auto-synced on {today}",
            }
        )

        # Also record in DailyAssetValuation for historical tracking
        # This is linked to DailyPortfolioValuation which is created in _record_portfolio_valuation
        from portfolio.models import DailyAssetValuation, DailyPortfolioValuation, MarketDataProvider

        # Get or create the daily portfolio valuation first
        portfolio_valuation, _ = DailyPortfolioValuation.objects.get_or_create(
            portfolio=asset.portfolio,
            valuation_date=today,
            defaults={
                "total_market_value": Decimal("0"),
                "total_cost_basis": Decimal("0"),
                "total_unrealized_pl": Decimal("0"),
                "total_unrealized_pl_percent": Decimal("0"),
                "daily_pl": Decimal("0"),
                "daily_pl_percent": Decimal("0"),
                "assets_synced": 0,
                "assets_stale": 0,
                "assets_failed": 0,
                "sync_completed_at": timezone.now(),
            }
        )

        # Calculate unrealized P&L
        cost_basis = Decimal("0")
        if hasattr(asset, 'cost_basis') and asset.cost_basis:
            cost_basis = asset.cost_basis
        elif hasattr(asset, 'purchase_price') and asset.purchase_price and asset.quantity:
            cost_basis = asset.purchase_price * asset.quantity
        unrealized_pl = value - cost_basis if cost_basis > 0 else Decimal("0")
        unrealized_pl_percent = (unrealized_pl / cost_basis * 100) if cost_basis > 0 else Decimal("0")

        # Get provider reference
        provider_name = quote.raw_data.get("provider_used", "unknown") if quote.raw_data else "unknown"
        provider = MarketDataProvider.objects.filter(provider_type=provider_name).first()

        DailyAssetValuation.objects.update_or_create(
            daily_portfolio_valuation=portfolio_valuation,
            asset=asset,
            defaults={
                "quantity": asset.quantity,
                "current_price": quote.price,
                "price_currency": quote.currency,
                "current_value": value,
                "cost_basis": cost_basis,
                "unrealized_pl": unrealized_pl,
                "unrealized_pl_percent": unrealized_pl_percent,
                "daily_pl": Decimal("0"),  # Would need previous day's price to calculate
                "daily_pl_percent": Decimal("0"),
                "price_source": provider,
                "last_price_date": today,
            }
        )

    def _update_asset_latest_price(self, asset: Asset, quote: PriceQuote) -> None:
        """Update the asset's latest_price/latest_nav field after sync.

        This ensures the pure-analytics bridge can read the latest price
        from the asset model (stock.latest_price, fund.latest_nav, etc.)
        """
        from decimal import Decimal

        # For stocks
        if hasattr(asset, 'stock'):
            asset.stock.latest_price = quote.price
            asset.stock.save(update_fields=['latest_price'])

        # For funds/mutual funds
        elif hasattr(asset, 'fund'):
            asset.fund.latest_nav = quote.price
            asset.fund.save(update_fields=['latest_nav'])

        # For gold
        elif hasattr(asset, 'gold'):
            asset.gold.latest_unit_price = quote.price
            asset.gold.save(update_fields=['latest_unit_price'])

        # For cash accounts - update balance via purchase_price as balance proxy
        elif hasattr(asset, 'cashaccount'):
            # For cash, the "price" is the exchange rate, quantity is the USD amount
            # The balance in PKR = quantity * price (exchange rate)
            # We don't update the balance field directly as it's computed elsewhere
            pass

        # For bonds - update market price if applicable
        elif hasattr(asset, 'bond'):
            asset.bond.price_percent = (quote.price / asset.bond.face_value) * Decimal("100") if asset.bond.face_value else Decimal("100")
            asset.bond.save(update_fields=['price_percent'])

    def _record_portfolio_valuation(self, portfolio: Portfolio, total_value: Decimal, asset_valuations: dict) -> None:
        """Record daily portfolio valuation."""
        from portfolio.models import DailyPortfolioValuation
        from decimal import Decimal

        today = date.today()

        # Calculate total cost basis for the portfolio
        total_cost = Decimal("0")
        for asset in portfolio.assets.all():
            # Use cost_basis field if available (total cost), otherwise use purchase_price * quantity
            if hasattr(asset, 'cost_basis') and asset.cost_basis:
                total_cost += asset.cost_basis
            elif hasattr(asset, 'purchase_price') and asset.purchase_price and asset.quantity:
                total_cost += asset.purchase_price * asset.quantity

        total_unrealized_pl = total_value - total_cost if total_cost > 0 else Decimal("0")
        total_unrealized_pl_percent = (total_unrealized_pl / total_cost * 100) if total_cost > 0 else Decimal("0")

        # Calculate daily P&L by comparing with previous day's valuation
        previous_valuation = DailyPortfolioValuation.objects.filter(
            portfolio=portfolio,
            valuation_date__lt=today
        ).order_by('-valuation_date').first()

        daily_pl = Decimal("0")
        daily_pl_percent = Decimal("0")
        if previous_valuation and previous_valuation.total_market_value:
            daily_pl = total_value - previous_valuation.total_market_value
            daily_pl_percent = (daily_pl / previous_valuation.total_market_value * 100) if previous_valuation.total_market_value > 0 else Decimal("0")

        DailyPortfolioValuation.objects.update_or_create(
            portfolio=portfolio,
            valuation_date=today,
            defaults={
                "total_market_value": total_value,
                "total_cost_basis": total_cost,
                "total_unrealized_pl": total_unrealized_pl,
                "total_unrealized_pl_percent": total_unrealized_pl_percent,
                "daily_pl": daily_pl,
                "daily_pl_percent": daily_pl_percent,
                "previous_valuation": previous_valuation,
                "assets_synced": len(asset_valuations),
                "assets_stale": 0,
                "assets_failed": 0,
                "sync_completed_at": timezone.now(),
            }
        )

    def _check_alerts(self, asset: Asset, quote: PriceQuote, current_value: Decimal) -> List[PriceAlert]:
        """Check for alert conditions and create alerts if triggered."""
        alerts = []

        # 1. Significant price change (>5% daily)
        if quote.change_percent and abs(quote.change_percent) >= Decimal("5"):
            alert = PriceAlert.objects.create(
                portfolio=asset.portfolio,
                asset=asset,
                alert_type=PriceAlert.AlertType.SIGNIFICANT_CHANGE,
                severity=PriceAlert.Severity.WARNING if quote.change_percent < 0 else PriceAlert.Severity.INFO,
                message=f"{asset.name} moved {quote.change_percent}% to {quote.price} {quote.currency}/{quote.unit}",
                triggered_value=quote.change_percent,
                threshold_percent=Decimal("5"),
                change_percent=quote.change_percent,
            )
            alerts.append(alert)

        # 2. Stale price check (no update in >2 days for daily assets)
        # This would be checked in a separate scheduled task

        # 3. Threshold breach (user-defined)
        # Check asset-specific thresholds if configured
        # Note: alert_thresholds doesn't exist yet on Asset model

        return alerts

    def sync_all_portfolios(self) -> dict:
        """Synchronize prices for all active portfolios.

        Used by scheduled management command.
        """
        from portfolio.models import SyncJobLog

        overall_start = timezone.now()
        total_synced = 0
        total_failed = 0
        total_alerts = 0
        all_errors = []

        # Create a master job log
        master_log = SyncJobLog.objects.create(
            job_type="full_sync",
            status="running",
            started_at=overall_start,
        )

        portfolios = Portfolio.objects.filter(is_active=True)

        for portfolio in portfolios:
            # Create sub-job log
            job_log = SyncJobLog.objects.create(
                job_type="portfolio_sync",
                portfolio=portfolio,
                status="running",
                started_at=timezone.now(),
                parent_job=master_log,
            )

            try:
                result = self.sync_portfolio_prices(portfolio, job_log)
                total_synced += result["synced_assets"]
                total_failed += result["failed_assets"]
                total_alerts += result["alerts_generated"]
                all_errors.extend(result["errors"])
            except Exception as e:
                job_log.status = "failed"
                job_log.errors = str(e)
                job_log.completed_at = timezone.now()
                job_log.save()
                logger.error(f"Portfolio sync failed for {portfolio.name}: {e}")

        master_log.assets_synced = total_synced
        master_log.assets_failed = total_failed
        master_log.alerts_generated = total_alerts
        master_log.errors = "\n".join(all_errors) if all_errors else ""
        master_log.completed_at = timezone.now()
        master_log.status = "completed" if total_failed == 0 else "partial"
        master_log.save()

        return {
            "portfolios_processed": portfolios.count(),
            "total_synced": total_synced,
            "total_failed": total_failed,
            "total_alerts": total_alerts,
            "duration_seconds": (timezone.now() - overall_start).total_seconds(),
        }

    def get_latest_price(self, asset: Asset) -> Optional[PriceQuote]:
        """Get the most recent price snapshot for an asset."""
        from portfolio.models import MarketPriceSnapshot

        snapshot = MarketPriceSnapshot.objects.filter(asset=asset).order_by("-created_at").first()
        if snapshot:
            return PriceQuote(
                price=snapshot.price,
                currency=snapshot.price_currency,
                unit=snapshot.price_unit,
                source=snapshot.source,
                is_verified=snapshot.is_verified,
                raw_data=snapshot.raw_response,
                change_absolute=snapshot.change_absolute,
                change_percent=snapshot.change_percent,
                yield_to_maturity=snapshot.yield_to_maturity,
            )
        return None

    def get_price_history(self, asset: Asset, days: int = 30) -> List[PriceQuote]:
        """Get price history for an asset over specified days."""
        from portfolio.models import MarketPriceSnapshot
        from datetime import timedelta

        cutoff = timezone.now() - timedelta(days=days)
        snapshots = MarketPriceSnapshot.objects.filter(
            asset=asset,
            created_at__gte=cutoff
        ).order_by("created_at")

        return [
            PriceQuote(
                price=s.price,
                currency=s.price_currency,
                unit=s.price_unit,
                source=s.source,
                is_verified=s.is_verified,
                raw_data=s.raw_response,
                change_absolute=s.change_absolute,
                change_percent=s.change_percent,
                yield_to_maturity=s.yield_to_maturity,
            )
            for s in snapshots
        ]


# Backwards compatibility with old fetcher class
class PakistaniMarketDataFetcher:
    """Legacy fetcher - delegates to MarketDataService."""

    @staticmethod
    def fetch_psx_stock_price(ticker: str):
        provider = PSXDataProvider()
        try:
            quote = provider.fetch_price(ticker)
            return quote.price
        except:
            return None

    @staticmethod
    def fetch_gold_rate_pkrs():
        provider = GoldDataProvider()
        try:
            quote = provider.fetch_price("tola")
            return quote.price
        except:
            return None

    @classmethod
    def sync_portfolio_market_prices(cls, portfolio) -> dict:
        service = MarketDataService()
        return service.sync_portfolio_prices(portfolio)