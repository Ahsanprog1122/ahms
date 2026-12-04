# AHMS Model Change Requests

This document tracks required database model modifications for the Automated Market Price Synchronization system.

---

## Phase 1: Market Data Synchronization Models

### New Models Required

#### 1. `MarketDataProvider`
Stores configuration for each market data provider (PSX, MUFAP, APGJSA, SBP, etc.).

```python
class MarketDataProvider(models.Model):
    class ProviderType(models.TextChoices):
        PSX = "psx", "Pakistan Stock Exchange"
        MUFAP = "mufap", "Mutual Funds Association of Pakistan"
        APGJSA = "apgsa", "All Pakistan Gems & Jewellers Association"
        SBP = "sbp", "State Bank of Pakistan"
        FMAP = "fmap", "Financial Market Association of Pakistan"
        FBR = "fbr", "Federal Board of Revenue"
        MANUAL = "manual", "Manual Entry"

    name = models.CharField(max_length=100)
    provider_type = models.CharField(max_length=20, choices=ProviderType.choices)
    base_url = models.URLField(help_text="Base API endpoint or website URL")
    api_key_env_var = models.CharField(max_length=100, blank=True, default="", help_text="Environment variable name for API key")
    is_active = models.BooleanField(default=True)
    update_frequency_hours = models.PositiveIntegerField(default=24, help_text="How often this provider updates")
    priority = models.PositiveIntegerField(default=1, help_text="Lower number = higher priority for fallback")
    rate_limit_per_minute = models.PositiveIntegerField(default=60)
    timeout_seconds = models.PositiveIntegerField(default=30)
    configuration = models.JSONField(default=dict, blank=True, help_text="Provider-specific config")
    last_successful_sync = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

#### 2. `AssetPriceMapping`
Maps portfolio assets to their market data source identifiers.

```python
class AssetPriceMapping(models.Model):
    asset = models.OneToOneField(
        'Asset',
        on_delete=models.CASCADE,
        related_name="price_mapping"
    )
    # Provider-specific identifiers
    psx_ticker = models.CharField(max_length=20, blank=True, default="")
    mufap_fund_code = models.CharField(max_length=50, blank=True, default="")
    gold_unit_type = models.CharField(max_length=20, blank=True, default="tola")  # tola, gram, ounce
    forex_pair = models.CharField(max_length=10, blank=True, default="")  # e.g., "USD/PKR"
    bond_isin = models.CharField(max_length=12, blank=True, default="")
    fbr_property_ref = models.CharField(max_length=100, blank=True, default="")
    vehicle_make_model = models.CharField(max_length=200, blank=True, default="")
    
    # Provider preferences (for fallback ordering)
    preferred_provider = models.ForeignKey(
        'MarketDataProvider',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="primary_mappings"
    )
    fallback_providers = models.ManyToManyField(
        'MarketDataProvider',
        blank=True,
        related_name="fallback_mappings"
    )
    
    # Synchronization settings
    auto_sync_enabled = models.BooleanField(default=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    last_sync_status = models.CharField(
        max_length=20,
        choices=[
            ("success", "Success"),
            ("failed", "Failed"),
            ("partial", "Partial"),
            ("stale", "Stale"),
        ],
        default="stale"
    )
    last_error_message = models.TextField(blank=True, default="")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

#### 3. `MarketPriceSnapshot`
Stores raw market prices from each provider (append-only, never overwritten).

```python
class MarketPriceSnapshot(models.Model):
    class Source(models.TextChoices):
        API = "api", "Live API"
        SCRAPER = "scraper", "Web Scraper"
        MANUAL = "manual", "Manual Entry"
        CALCULATED = "calculated", "Calculated/Derived"

    provider = models.ForeignKey(
        'MarketDataProvider',
        on_delete=models.PROTECT,
        related_name="price_snapshots"
    )
    asset_mapping = models.ForeignKey(
        'AssetPriceMapping',
        on_delete=models.CASCADE,
        related_name="price_snapshots"
    )
    # Price data
    price = models.DecimalField(max_digits=18, decimal_places=4)
    price_currency = models.CharField(max_length=10, default="PKR")
    price_unit = models.CharField(max_length=20, default="", help_text="Per share, per unit, per tola, etc.")
    
    # Additional market data
    change_absolute = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    change_percent = models.DecimalField(max_digits=7, decimal_places=3, null=True, blank=True)
    volume = models.DecimalField(max_digits=20, decimal_places=0, null=True, blank=True)
    market_cap = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    
    # For bonds/fixed income
    yield_to_maturity = models.DecimalField(max_digits=7, decimal_places=4, null=True, blank=True)
    accrued_interest = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    
    # Metadata
    snapshot_date = models.DateField()
    snapshot_time = models.TimeField()
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.API)
    raw_response = models.JSONField(default=dict, blank=True, help_text="Original provider response")
    is_verified = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ["-snapshot_date", "-snapshot_time", "-id"]
        indexes = [
            models.Index(fields=["asset_mapping", "-snapshot_date"]),
            models.Index(fields=["provider", "snapshot_date"]),
        ]
```

#### 4. `DailyPortfolioValuation`
Daily portfolio-level P/L snapshot for historical tracking.

```python
class DailyPortfolioValuation(models.Model):
    portfolio = models.ForeignKey(
        'Portfolio',
        on_delete=models.CASCADE,
        related_name="daily_valuations"
    )
    valuation_date = models.DateField()
    
    # Portfolio-level metrics
    total_market_value = models.DecimalField(max_digits=20, decimal_places=2)
    total_cost_basis = models.DecimalField(max_digits=20, decimal_places=2)
    total_unrealized_pl = models.DecimalField(max_digits=20, decimal_places=2)
    total_unrealized_pl_percent = models.DecimalField(max_digits=7, decimal_places=3)
    
    # Daily P/L
    daily_pl = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    daily_pl_percent = models.DecimalField(max_digits=7, decimal_places=3, default=Decimal("0.000"))
    
    # Previous day reference
    previous_valuation = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="next_day_valuation"
    )
    
    # Synchronization info
    assets_synced = models.PositiveIntegerField(default=0)
    assets_stale = models.PositiveIntegerField(default=0)
    assets_failed = models.PositiveIntegerField(default=0)
    sync_completed_at = models.DateTimeField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ["-valuation_date"]
        unique_together = [["portfolio", "valuation_date"]]
        indexes = [
            models.Index(fields=["portfolio", "-valuation_date"]),
        ]
```

#### 5. `DailyAssetValuation`
Daily asset-level P/L snapshot.

```python
class DailyAssetValuation(models.Model):
    daily_portfolio_valuation = models.ForeignKey(
        'DailyPortfolioValuation',
        on_delete=models.CASCADE,
        related_name="asset_valuations"
    )
    asset = models.ForeignKey(
        'Asset',
        on_delete=models.CASCADE,
        related_name="daily_valuations"
    )
    
    # Position
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    
    # Prices
    current_price = models.DecimalField(max_digits=18, decimal_places=4)
    previous_price = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    price_currency = models.CharField(max_length=10, default="PKR")
    
    # Values
    current_value = models.DecimalField(max_digits=20, decimal_places=2)
    cost_basis = models.DecimalField(max_digits=20, decimal_places=2)
    
    # P/L
    unrealized_pl = models.DecimalField(max_digits=20, decimal_places=2)
    unrealized_pl_percent = models.DecimalField(max_digits=7, decimal_places=3)
    daily_pl = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    daily_pl_percent = models.DecimalField(max_digits=7, decimal_places=3, default=Decimal("0.000"))
    
    # Synchronization
    price_source = models.ForeignKey(
        'MarketDataProvider',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="daily_valuations"
    )
    price_snapshot = models.ForeignKey(
        'MarketPriceSnapshot',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="daily_valuations"
    )
    is_stale = models.BooleanField(default=False)
    last_price_date = models.DateField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ["-daily_portfolio_valuation__valuation_date", "asset__name"]
        indexes = [
            models.Index(fields=["asset", "-daily_portfolio_valuation__valuation_date"]),
        ]
```

#### 6. `PriceAlert`
Alert configuration and triggered alerts for price movements.

```python
class PriceAlert(models.Model):
    class AlertType(models.TextChoices):
        SIGNIFICANT_CHANGE = "significant_change", "Significant Price Change"
        DAILY_LOSS_THRESHOLD = "daily_loss_threshold", "Daily Portfolio Loss Threshold"
        STALE_PRICE = "stale_price", "Stale/Outdated Price"
        PROVIDER_FAILURE = "provider_failure", "Data Provider Failure"
        NEW_VALUATION = "new_valuation", "New Market Valuation Available"
    
    class Severity(models.TextChoices):
        INFO = "info", "Info"
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    portfolio = models.ForeignKey(
        'Portfolio',
        on_delete=models.CASCADE,
        related_name="price_alerts"
    )
    asset = models.ForeignKey(
        'Asset',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="price_alerts"
    )
    
    alert_type = models.CharField(max_length=30, choices=AlertType.choices)
    severity = models.CharField(max_length=10, choices=Severity.choices, default=Severity.MEDIUM)
    
    # Configuration (for threshold-based alerts)
    threshold_percent = models.DecimalField(max_digits=7, decimal_places=3, null=True, blank=True)
    threshold_absolute = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    
    # Trigger details
    triggered_at = models.DateTimeField(auto_now_add=True)
    triggered_value = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    previous_value = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    change_percent = models.DecimalField(max_digits=7, decimal_places=3, null=True, blank=True)
    
    message = models.TextField()
    is_acknowledged = models.BooleanField(default=False)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="acknowledged_price_alerts"
    )
    
    class Meta:
        ordering = ["-triggered_at"]
        indexes = [
            models.Index(fields=["portfolio", "-triggered_at"]),
            models.Index(fields=["asset", "-triggered_at"]),
        ]
```

#### 7. `SyncJobLog`
Audit trail for synchronization jobs.

```python
class SyncJobLog(models.Model):
    class Status(models.TextChoices):
        STARTED = "started", "Started"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        PARTIAL = "partial", "Partially Completed"
        FAILED = "failed", "Failed"

    portfolio = models.ForeignKey(
        'Portfolio',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="sync_jobs"
    )
    provider = models.ForeignKey(
        'MarketDataProvider',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sync_jobs"
    )
    
    job_type = models.CharField(
        max_length=30,
        choices=[
            ("scheduled", "Scheduled Daily Sync"),
            ("manual", "Manual Trigger"),
            ("retry", "Retry Failed"),
            ("initial", "Initial Full Sync"),
        ],
        default="scheduled"
    )
    
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.STARTED)
    
    # Statistics
    total_assets = models.PositiveIntegerField(default=0)
    assets_succeeded = models.PositiveIntegerField(default=0)
    assets_failed = models.PositiveIntegerField(default=0)
    assets_skipped = models.PositiveIntegerField(default=0)
    
    # Timing
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    
    # Errors
    error_summary = models.TextField(blank=True, default="")
    detailed_errors = models.JSONField(default=list, blank=True)
    
    class Meta:
        ordering = ["-started_at"]
        indexes = [
            models.Index(fields=["portfolio", "-started_at"]),
            models.Index(fields=["provider", "-started_at"]),
        ]
```

---

## Phase 2: Additional Fields for Existing Models

### `Asset` model additions:
- `price_stale_threshold_hours` - hours before price considered stale (default: 48)
- `last_market_price_sync` - DateTimeField for tracking sync

### `AssetValuation` model additions:
- `market_price_snapshot` - ForeignKey to MarketPriceSnapshot (optional link)
- `is_auto_generated` - BooleanField for distinguishing manual vs auto valuations

---

## Implementation Notes

1. **Abdul handles all model modifications** - this document serves as the specification
2. **All monetary fields use DecimalField** with max_digits=18/20, decimal_places=2/4
3. **Append-only pattern** for all price history (never overwrite)
4. **Indexes** on commonly queried fields (portfolio+date, asset+date)
5. **Environment variables** for API keys via `api_key_env_var` field
6. **Fallback provider chain** via priority and fallback_providers many-to-many

---

## Approval Status

| Model | Status | Notes |
|-------|--------|-------|
| MarketDataProvider | ✅ Approved | |
| AssetPriceMapping | ✅ Approved | |
| MarketPriceSnapshot | ✅ Approved | |
| DailyPortfolioValuation | ✅ Approved | |
| DailyAssetValuation | ✅ Approved | |
| PriceAlert | ✅ Approved | |
| SyncJobLog | ✅ Approved | |

*All models approved for implementation by Abdul Jabbar.*