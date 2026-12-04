"""portfolio models.

Implemented by Abdul Jabbar following AHMS specifications.
Strictly uses DecimalField for all monetary values.
Uses multi-table inheritance for Asset child models.
All queries are scoped to the authenticated user's portfolio.
"""

from decimal import Decimal
from django.conf import settings
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


class Portfolio(models.Model):
    """Container for a user's assets."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="portfolios",
        help_text="User who owns this portfolio.",
    )
    name = models.CharField(max_length=150, default="Primary Portfolio")
    description = models.TextField(blank=True, default="")
    base_currency = models.CharField(max_length=10, default="PKR")
    is_default = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_default", "name"]
        verbose_name = "Portfolio"
        verbose_name_plural = "Portfolios"

    def __str__(self):
        return f"{self.name} ({self.user.username})"


class Asset(models.Model):
    """Parent model for all physical and financial assets.

    Uses Multi-Table Inheritance so concrete assets (Stock, Bond, RealEstate, etc.)
    get their own tables linked via an automatic OneToOneField.
    """

    class Category(models.TextChoices):
        STOCKS = "stocks", "Stocks / Equities"
        BONDS = "bonds", "Bonds / Fixed Income"
        FUNDS = "funds", "Mutual Funds / ETFs"
        CASH = "cash", "Cash & Bank Accounts"
        GOLD = "gold", "Gold & Precious Metals"
        REAL_ESTATE = "real_estate", "Real Estate & Land"
        VEHICLES = "vehicles", "Vehicles & Automobiles"
        OTHER = "other", "Other Physical Asset"

    portfolio = models.ForeignKey(
        Portfolio,
        on_delete=models.CASCADE,
        related_name="assets",
    )
    name = models.CharField(max_length=200, help_text="Descriptive asset name.")
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
        help_text="Asset classification category.",
    )
    is_liquid = models.BooleanField(
        default=False,
        help_text="Whether this asset can be rapidly converted to cash without significant price discount.",
    )
    purchase_price = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Price per unit at purchase in PKR.",
    )
    purchase_date = models.DateField(help_text="Date of acquisition.")
    quantity = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal("1.0000"),
        validators=[MinValueValidator(Decimal("0.0001"))],
        help_text="Quantity or units owned.",
    )
    costs = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Initial transaction fees, commission, taxes, or registration costs in PKR.",
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-purchase_date", "name"]

    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"

    @property
    def cost_basis(self) -> Decimal:
        """Total cost basis = (purchase_price * quantity) + costs."""
        return (self.purchase_price * self.quantity) + self.costs

    def get_latest_valuation(self):
        """Returns the most recent valuation record or None."""
        return self.valuations.order_by("-valuation_date", "-id").first()

    def get_current_value(self) -> Decimal:
        """Fallback current value from latest valuation or cost basis."""
        latest = self.get_latest_valuation()
        if latest:
            return latest.value
        return self.cost_basis


# --- Child Asset Models (Financial Assets) ---

class Stock(Asset):
    """Listed equities holding."""

    ticker = models.CharField(max_length=20, help_text="PSX Ticker symbol (e.g. ENGRO, OGDC).")
    exchange = models.CharField(max_length=50, default="PSX")
    latest_price = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Latest market closing price per share.",
    )

    def save(self, *args, **kwargs):
        self.category = Asset.Category.STOCKS
        self.is_liquid = True
        super().save(*args, **kwargs)


class Bond(Asset):
    """Fixed-income security holding."""

    face_value = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        help_text="Face value per certificate.",
    )
    price_percent = models.DecimalField(
        max_digits=7,
        decimal_places=3,
        default=Decimal("100.000"),
        help_text="Clean price as % of face value (e.g. 100.000).",
    )
    accrued_interest = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Accrued interest since last coupon payment.",
    )
    coupon_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Annual coupon rate percentage (e.g. 15.50 for 15.5%).",
    )
    maturity_date = models.DateField(null=True, blank=True)

    def save(self, *args, **kwargs):
        self.category = Asset.Category.BONDS
        self.is_liquid = True
        super().save(*args, **kwargs)


class Fund(Asset):
    """Mutual Fund or ETF holding."""

    fund_code = models.CharField(max_length=50, blank=True, default="")
    fund_manager = models.CharField(max_length=150, blank=True, default="")
    latest_nav = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Latest Net Asset Value per unit.",
    )

    def save(self, *args, **kwargs):
        self.category = Asset.Category.FUNDS
        self.is_liquid = True
        super().save(*args, **kwargs)


class CashAccount(Asset):
    """Bank deposits, savings accounts, or physical cash."""

    bank_name = models.CharField(max_length=150, blank=True, default="")
    account_number = models.CharField(max_length=50, blank=True, default="")
    interest_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Annual savings interest / profit rate.",
    )

    def save(self, *args, **kwargs):
        self.category = Asset.Category.CASH
        self.is_liquid = True
        super().save(*args, **kwargs)


# --- Child Asset Models (Physical Assets) ---

class Gold(Asset):
    """Gold bullion, coins, or jewelry."""

    unit_type = models.CharField(
        max_length=20,
        choices=[("tola", "Tola"), ("gram", "Gram"), ("ounce", "Ounce")],
        default="tola",
    )
    purity = models.CharField(max_length=20, default="24K")
    latest_unit_price = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Latest market price per unit (e.g. per tola).",
    )

    def save(self, *args, **kwargs):
        self.category = Asset.Category.GOLD
        self.is_liquid = True  # Liquid in AHMS rules
        super().save(*args, **kwargs)


class RealEstate(Asset):
    """Physical plots, houses, commercial buildings."""

    class PropertyType(models.TextChoices):
        LAND = "land", "Vacant Land / Plot"
        RESIDENTIAL = "residential", "Residential House / Apartment"
        COMMERCIAL = "commercial", "Commercial Building / Shop"
        AGRICULTURAL = "agricultural", "Agricultural Land"

    property_type = models.CharField(
        max_length=30,
        choices=PropertyType.choices,
        default=PropertyType.LAND,
    )
    area_size = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("1.00"),
    )
    area_unit = models.CharField(
        max_length=20,
        choices=[("marla", "Marla"), ("kanal", "Kanal"), ("sqft", "Sq. Ft"), ("acre", "Acre")],
        default="marla",
    )
    location = models.CharField(max_length=255, blank=True, default="")

    def save(self, *args, **kwargs):
        self.category = Asset.Category.REAL_ESTATE
        self.is_liquid = False
        super().save(*args, **kwargs)


# --- Supporting Tracking Records (Append-Only) ---

class AssetValuation(models.Model):
    """Historical valuation entry.

    Rule: Never overwrite an existing valuation; always add a new row.
    """

    class Source(models.TextChoices):
        MANUAL = "manual", "Manual Entry"
        API = "api", "Market Data API"
        APPRAISAL = "appraisal", "Certified Appraisal"

    asset = models.ForeignKey(
        Asset,
        on_delete=models.CASCADE,
        related_name="valuations",
    )
    valuation_date = models.DateField(help_text="Date of valuation record.")
    value = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Total market value of the asset at this date in PKR.",
    )
    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        default=Source.MANUAL,
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-valuation_date", "-id"]
        verbose_name = "Asset Valuation"
        verbose_name_plural = "Asset Valuations"

    def __str__(self):
        return f"{self.asset.name} - {self.value} PKR ({self.valuation_date})"


class Transaction(models.Model):
    """Buy, Sell, or Expense transaction log."""

    class TxType(models.TextChoices):
        BUY = "buy", "Purchase"
        SELL = "sell", "Sale"
        EXPENSE = "expense", "Capital / Maintenance Expense"

    asset = models.ForeignKey(
        Asset,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    transaction_type = models.CharField(max_length=20, choices=TxType.choices)
    transaction_date = models.DateField()
    quantity = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        validators=[MinValueValidator(Decimal("0.0001"))],
    )
    price_per_unit = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    fees = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-transaction_date", "-id"]

    def __str__(self):
        return f"{self.get_transaction_type_display()} {self.quantity} of {self.asset.name}"


class Income(models.Model):
    """Income received from an asset (Dividends, Interest, Rent)."""

    class IncomeType(models.TextChoices):
        DIVIDEND = "dividend", "Dividend"
        INTEREST = "interest", "Interest / Profit"
        RENT = "rent", "Rental Income"
        OTHER = "other", "Other Yield"

    asset = models.ForeignKey(
        Asset,
        on_delete=models.CASCADE,
        related_name="incomes",
    )
    income_type = models.CharField(max_length=20, choices=IncomeType.choices)
    amount = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Income amount in PKR.",
    )
    received_date = models.DateField()
    tax_deducted = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_date", "-id"]

    def __str__(self):
        return f"{self.get_income_type_display()} PKR {self.amount} ({self.received_date})"


# --- Health Scoring, Settings & Reports ---

class ScoreSetting(models.Model):
    """Configurable weights and limits for portfolio health calculation."""

    portfolio = models.OneToOneField(
        Portfolio,
        on_delete=models.CASCADE,
        related_name="score_setting",
    )
    weight_profitability = models.DecimalField(
        max_digits=4, decimal_places=2, default=Decimal("0.25"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("1.00"))],
    )
    weight_diversification = models.DecimalField(
        max_digits=4, decimal_places=2, default=Decimal("0.20"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("1.00"))],
    )
    weight_liquidity = models.DecimalField(
        max_digits=4, decimal_places=2, default=Decimal("0.15"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("1.00"))],
    )
    weight_risk = models.DecimalField(
        max_digits=4, decimal_places=2, default=Decimal("0.15"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("1.00"))],
    )
    weight_growth = models.DecimalField(
        max_digits=4, decimal_places=2, default=Decimal("0.15"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("1.00"))],
    )
    weight_income = models.DecimalField(
        max_digits=4, decimal_places=2, default=Decimal("0.10"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("1.00"))],
    )

    def __str__(self):
        return f"ScoreSetting for {self.portfolio.name}"


class HealthAssessment(models.Model):
    """Snapshot of portfolio health score evaluation."""

    portfolio = models.ForeignKey(
        Portfolio,
        on_delete=models.CASCADE,
        related_name="health_assessments",
    )
    assessment_date = models.DateField(auto_now_add=True)
    total_score = models.DecimalField(max_digits=5, decimal_places=2)
    band = models.CharField(max_length=50)  # Healthy, Moderately Healthy, Needs Improvement, Financially Weak

    profitability_score = models.DecimalField(max_digits=5, decimal_places=2)
    diversification_score = models.DecimalField(max_digits=5, decimal_places=2)
    liquidity_score = models.DecimalField(max_digits=5, decimal_places=2)
    risk_score = models.DecimalField(max_digits=5, decimal_places=2)
    growth_score = models.DecimalField(max_digits=5, decimal_places=2)
    income_score = models.DecimalField(max_digits=5, decimal_places=2)

    hhi = models.DecimalField(max_digits=7, decimal_places=4)
    largest_holding_share = models.DecimalField(max_digits=5, decimal_places=4)
    liquid_share = models.DecimalField(max_digits=5, decimal_places=4)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.portfolio.name}: {self.total_score}/100 ({self.band}) on {self.assessment_date}"


class Alert(models.Model):
    """Decision-support alert associated with a health assessment."""

    assessment = models.ForeignKey(
        HealthAssessment,
        on_delete=models.CASCADE,
        related_name="alerts",
    )
    severity = models.CharField(
        max_length=20,
        choices=[("high", "High"), ("medium", "Medium"), ("low", "Low"), ("info", "Info")],
        default="medium",
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    recommendation = models.TextField()
    is_dismissed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"[{self.severity.upper()}] {self.title}"


class FinancialReport(models.Model):
    """Archived PDF or CSV report generation record."""

    portfolio = models.ForeignKey(
        Portfolio,
        on_delete=models.CASCADE,
        related_name="reports",
    )
    report_type = models.CharField(
        max_length=20,
        choices=[("pdf", "PDF Document"), ("csv", "CSV Spreadsheet")],
    )
    title = models.CharField(max_length=200)
    generated_at = models.DateTimeField(auto_now_add=True)
    file_path = models.CharField(max_length=500, blank=True, default="")

    def __str__(self):
        return f"{self.title} ({self.report_type.upper()}) - {self.generated_at.date()}"


# =====================================================================
# MARKET DATA SYNCHRONIZATION MODELS (Phase 1)
# =====================================================================

class MarketDataProvider(models.Model):
    """Stores configuration for each market data provider (PSX, MUFAP, APGJSA, SBP, etc.)."""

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

    class Meta:
        ordering = ["priority", "name"]

    def __str__(self):
        return f"{self.name} ({self.get_provider_type_display()})"


class AssetPriceMapping(models.Model):
    """Maps portfolio assets to their market data source identifiers."""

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
    bond_descriptive_code = models.CharField(max_length=50, blank=True, default="")  # e.g., "T-BILL 3M"
    fbr_property_ref = models.CharField(max_length=100, blank=True, default="")
    dc_city = models.CharField(max_length=100, blank=True, default="")
    dc_area = models.CharField(max_length=100, blank=True, default="")
    vehicle_make_model = models.CharField(max_length=200, blank=True, default="")
    manual_identifier = models.CharField(max_length=200, blank=True, default="")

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

    class Meta:
        ordering = ["asset__name"]

    def __str__(self):
        return f"Price mapping for {self.asset.name}"


class MarketPriceSnapshot(models.Model):
    """Stores raw market prices from each provider (append-only, never overwritten)."""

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
    asset = models.ForeignKey(
        'Asset',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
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
            models.Index(fields=["asset", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.asset_mapping.asset.name}: {self.price} {self.price_currency}/{self.price_unit} ({self.snapshot_date})"


class DailyPortfolioValuation(models.Model):
    """Daily portfolio-level P/L snapshot for historical tracking."""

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
    total_unrealized_pl_percent = models.DecimalField(max_digits=10, decimal_places=3)

    # Daily P/L
    daily_pl = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    daily_pl_percent = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal("0.000"))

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

    def __str__(self):
        return f"{self.portfolio.name} - {self.valuation_date}: {self.total_market_value} PKR"


class DailyAssetValuation(models.Model):
    """Daily asset-level P/L snapshot."""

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
    unrealized_pl_percent = models.DecimalField(max_digits=10, decimal_places=3)
    daily_pl = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    daily_pl_percent = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal("0.000"))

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
            models.Index(fields=["asset", "-daily_portfolio_valuation"]),
        ]

    def __str__(self):
        return f"{self.asset.name} - {self.current_value} PKR ({self.unrealized_pl:+} PL)"


class PriceAlert(models.Model):
    """Alert configuration and triggered alerts for price movements."""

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

    def __str__(self):
        return f"[{self.severity.upper()}] {self.get_alert_type_display()} - {self.message[:50]}"


class SyncJobLog(models.Model):
    """Audit trail for synchronization jobs."""

    class Status(models.TextChoices):
        STARTED = "started", "Started"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        PARTIAL = "partial", "Partially Completed"
        FAILED = "failed", "Failed"

    class JobType(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled Daily Sync"
        MANUAL = "manual", "Manual Trigger"
        RETRY = "retry", "Retry Failed"
        INITIAL = "initial", "Initial Full Sync"
        PORTFOLIO_SYNC = "portfolio_sync", "Portfolio Sync (sub-job)"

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
    parent_job = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="child_jobs"
    )

    job_type = models.CharField(
        max_length=30,
        choices=JobType.choices,
        default=JobType.SCHEDULED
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

    def __str__(self):
        return f"{self.get_job_type_display()} - {self.portfolio or 'All'} - {self.status} ({self.started_at.date()})"


# --- Additional fields for existing models (Phase 2) ---
# These are added as comments for reference; Abdul will add via migrations
#
# class Asset(models.Model):
#     ...
#     price_stale_threshold_hours = models.PositiveIntegerField(default=48)
#     last_market_price_sync = models.DateTimeField(null=True, blank=True)
#
# class AssetValuation(models.Model):
#     ...
#     market_price_snapshot = models.ForeignKey(
#         'MarketPriceSnapshot',
#         on_delete=models.SET_NULL,
#         null=True,
#         blank=True,
#         related_name="valuations"
#     )
#     is_auto_generated = models.BooleanField(default=False)
