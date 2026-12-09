# Asset Health Management System (AHMS)
## CLASSROOM PRESENTATION GUIDE
### Comprehensive Project Documentation for Academic Review

---

## TABLE OF CONTENTS

1. [Executive Summary](#executive-summary)
2. [Project Architecture](#project-architecture)
3. [Technology Stack](#technology-stack)
4. [Database Design](#database-design)
5. [Core Modules & Files](#core-modules--files)
6. [Health Scoring Algorithm](#health-scoring-algorithm)
7. [Market Data Integration](#market-data-integration)
8. [API Endpoints](#api-endpoints)
9. [Deployment Configuration](#deployment-configuration)
10. [Code Flow Examples](#code-flow-examples)
11. [Key Design Decisions](#key-design-decisions)
12. [Testing Strategy](#testing-strategy)
13. [Q&A Preparation](#qa-preparation)

---

## EXECUTIVE SUMMARY

The **Asset Health Management System (AHMS)** is a Django-based web application that evaluates investor portfolios across six dimensions, producing a health score from 0-100 with actionable recommendations.

**Target Audience:** Pakistani investors managing stocks, bonds, mutual funds, gold, cash, and real estate in PKR.

**Key Features:**
- 6-dimension health scoring (Profitability, Diversification, Liquidity, Risk, Growth, Income)
- Real-time market data from PSX, MUFAP, Gold API, and forex providers
- Automated sync with graceful fallback to stale prices
- Deployable on Vercel with Neon.tech PostgreSQL

---

## PROJECT ARCHITECTURE

### System Overview

```
┌─────────────────┐
│  USER BROWSER   │ ◄─── HTTP Requests
│   (Frontend)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Django Server  │ ◄─── portfolio/views.py
│   (Backend)     │ ◄─── portfolio/api.py
└────────┬────────┘
         │ Django Models
         ▼
┌─────────────────┐
│  PostgreSQL DB  │ ◄─── Neon.tech (Production)
│   (Neon.tech)   │ ◄─── SQLite (Development)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Analytics      │ ◄─── portfolio/bridge.py
│  Engine (OOP)   │ ◄─── analytics/*.py
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Market Data    │ ◄─── portfolio/market_sync.py
│  Providers      │ ◄─── portfolio/market_providers/*
└─────────────────┘
```

### Architectural Layers

1. **Presentation Layer** (portfolios/views.py, templates/)
2. **Business Logic Layer** (portfolio/bridge.py, analytics/)
3. **Data Access Layer** (portfolio/models.py)
4. **External Services** (market data providers)
5. **Infrastructure** (Vercel, Neon.tech PostgreSQL)

---

## TECHNOLOGY STACK

| Layer | Technology | Version |
|-------|------------|---------|
| Backend Framework | Django | 3.x/4.x/6.x |
| Analytics Engine | Python OOP | 3.13 |
| Database | SQLite → PostgreSQL | Neon.tech |
| Frontend | HTML Templates | Tailwind CSS, Chart.js |
| REST API | Django REST Framework | - |
| Authentication | Django Allauth | Google OAuth |
| Static Files | WhiteNoise | - |
| Deployment | Vercel | Serverless |
| Testing | pytest | pytest-django |

---

## DATABASE DESIGN

### ER Diagram (Simplified)

```
User 1 ── M Portfolio
Portfolio 1 ── M Asset (Multi-table Inheritance)
    │
    ├── 1 ── M AssetValuation (append-only)
    ├── 1 ── M Transaction (FIFO)
    ├── 1 ── M Income
    ├── 0/1 ── ScoreSetting
    └── 0 ── M HealthAssessment
    └── 0 ── M Alert

Asset (abstract base)
    │
    ├─ Stock (ticker, latest_price)
    ├─ Bond (face_value, price_percent, coupon_rate)
    ├─ Fund (fund_code, latest_nav)
    ├─ CashAccount (bank_name, balance, interest_rate)
    ├─ Gold (unit_type, latest_unit_price)
    └─ RealEstate (property_type, area_size, location)

MarketPriceSnapshot
AssetPriceMapping
SyncJobLog
```

### Key Model Relationships

**File:** `portfolio/models.py:41-267`

```python
# Multi-table inheritance example
class Asset(models.Model):
    name = models.CharField(max_length=150)
    quantity = models.DecimalField(max_digits=15, decimal_places=4)
    category = models.CharField(max_length=50)
    # ... common fields

class Stock(Asset):
    ticker = models.CharField(max_length=10)
    # ... stock-specific fields

class Bond(Asset):
    face_value = models.DecimalField(max_digits=15, decimal_places=2)
    # ... bond-specific fields
```

---

## CORE MODULES & FILES

### 1. Models Layer

| File | Purpose | Lines |
|------|---------|-------|
| `portfolio/models.py` | Asset portfolio models | 41-267 |
| `market_data/models.py` | Market data infrastructure | 1-100+ |

**Key Classes:**
- `Portfolio` - User portfolio container
- `Asset` (abstract) - Base for all asset types
- `Stock`, `Bond`, `Fund`, `CashAccount`, `Gold`, `RealEstate` - Concrete assets
- `AssetValuation` - Historical valuations (append-only)
- `Transaction` - Buy/sell records with FIFO
- `Income` - Dividends, interest, rent
- `HealthAssessment` - Health score history
- `Alert` - Recommendations & warnings

### 2. Analytics Engine (Pure Python)

| File | Purpose | Lines |
|------|---------|-------|
| `analytics/base.py` | Base classes & dataclasses | 1-180 |
| `analytics/assets.py` | Concrete asset implementations | 1-205 |
| `analytics/portfolio.py` | Portfolio aggregation | 1-63 |
| `analytics/analyzers.py` | ROI, CAGR, HHI, FIFO | 1-95 |
| `analytics/evaluator.py` | **6-dimension health scoring** | 1-210 |
| `analytics/recommendations.py` | Alert generation | 1-101 |

### 3. Business Logic Layer

| File | Purpose | Lines |
|------|---------|-------|
| `portfolio/bridge.py` | Django ↔ Analytics adapter | 1-250 |
| `portfolio/market_sync.py` | Market data synchronization | 1-650 |

### 4. Presentation Layer

| File | Purpose | Lines |
|------|---------|-------|
| `portfolio/views.py` | All HTML views | 1-490 |
| `portfolio/api.py` | REST API endpoint | 1-64 |
| `portfolio/api_*.py` | Specialized API handlers | Various |
| `portfolio/urls.py` | URL routing | 1-34 |

---

## HEALTH SCORING ALGORITHM

### The 6 Dimensions ( evaluator.py:112-208)

#### ScoreCalculationMethod:
```python
def evaluate_portfolio(portfolio) -> HealthScoreResult:
    """Calculate 6-dimension health score"""
```

**Dimension Details:**

| Dimension | Weight | Target | Formula |
|-----------|--------|--------|---------|
| 💰 Profitability | 25% | 12% return | `(annual_return - 0) / (12 - 0) × 100` |
| 📊 Diversification | 20% | HHI < 0.8 | `(1 - HHI) / 0.8 × 100` |
| 💧 Liquidity | 15% | 50% liquid | `liquid_share / 0.50 × 100` |
| ⚠️ Risk | 15% | 20% max | `(0.60 - largest) / 0.40 × 100` |
| 📈 Growth | 15% | 10% p.a. | `growth_12m / 10 × 100` |
| 💵 Income | 10% | 4% yield | `yield / 4 × 100` |

**Total Score Formula:**
```
Total = P×0.25 + D×0.20 + L×0.15 + R×0.15 + G×0.15 + I×0.10
```

**Band Classification:**
- Healthy: 80-100
- Moderately Healthy: 60-79
- Needs Improvement: 40-59
- Financially Weak: 0-39

### Implementation Location:
**File:** `analytics/evaluator.py:112-208`

```python
def evaluate_portfolio(self, portfolio):
    # Extract metrics from assets
    profitability = self._calculate_profitability(portfolio)
    diversification = self._calculate_diversification(portfolio)  # HHI
    liquidity = self._calculate_liquidity(portfolio)
    risk = self._calculate_risk(portfolio)
    growth = self._calculate_growth(portfolio)
    income = self._calculate_income(portfolio)
    
    # Apply weights
    total_score = (
        profitability * 0.25 +
        diversification * 0.20 +
        liquidity * 0.15 +
        risk * 0.15 +
        growth * 0.15 +
        income * 0.10
    )
    
    return HealthScoreResult(
        total=round(total_score, 2),
        profitability=round(profitability, 1),
        diversification=round(diversification, 1),
        liquidity=round(liquidity, 1),
        risk=round(risk, 1),
        growth=round(growth, 1),
        income=round(income, 1),
        band=self._get_band(total_score)
    )
```

---

## MARKET DATA INTEGRATION

### Provider Chain Architecture

**File:** `portfolio/market_sync.py:54-64`

```python
PROVIDER_CHAIN = {
    "stock": ["psx"],           # PSX stocks
    "fund": ["mufap"],          # Mutual funds
    "gold": ["gold"],           # Gold rates
    "cash": ["forex"],          # USD/PKR rate
    "bond": ["bonds"],          # Bond yields
    "real_estate": ["real_estate"],  # Manual valuation only
}
```

### Data Flow: Market Sync

**File:** `portfolio/market_sync.py:238-303`

```
Dashboard → /api/market/sync/ → views.asset_sync()
    ↓
MarketDataService.sync_portfolio_prices()
    ↓
for asset in portfolio.assets.all():
    1. Get provider via PROVIDER_CHAIN[asset.category]
    2. Resolve market identifier (ticker, fund code)
    3. Call provider.fetch_price(identifier)
        ↓
    PSX Provider (psx_provider.py):
        - Try dps.psx.com.pk API
        - Fallback: capitalstake.com parsing
        - Extract price, change, volume
    4. Store in MarketPriceSnapshot (append-only)
    5. Update asset.latest_price/lately_nav
    6. Create new AssetValuation (append-only)
    7. Generate alerts for price changes
    ↓
Update DailyPortfolioValuation
Update SyncJobLog
Generate alerts if needed
```

### Error Handling

**File:** `portfolio/market_sync.py:170-200`

```python
try:
    quote = provider.fetch_price(identifier)
except Exception as e:
    # Fallback to stale valuation
    latest_val = asset.valuations.latest('valuation_date')
    quote = PriceQuote(
        price=latest_val.value,
        source=latest_val.source + " (stale)",
        is_verified=False
    )
    Alert.objects.create(type="provider_failure", asset=asset)
```

---

## API ENDPOINTS

### REST API Architecture

**File:** `portfolio/api.py:1-64`

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/health/` | GET | Portfolio health data (JSON) |
| `/api/market/sync/` | POST | Trigger market data sync |
| `/api/market/latest/` | GET | Latest prices for all assets |
| `/api/assets/{id}/history/` | GET | Historical valuations |
| `/api/assets/{id}/prices/` | GET | Price history |
| `/api/assets/{id}/sell/` | POST | Create sale transaction |
| `/api/reports/generate/` | POST | Generate PDF/CSV report |

### Example: Health API Response

```json
{
    "total_value": "125000.00",
    "cost_basis": "110000.00",
    "total_gain": "15000.00",
    "health_score": {
        "total": 76.5,
        "band": "moderately_healthy",
        "dimensions": {
            "profitability": 62.5,
            "diversification": 80.0,
            "liquidity": 100,
            "risk": 50,
            "growth": 20,
            "income": 25
        }
    },
    "alerts": [
        {
            "type": "concentration_risk",
            "message": "Stock ABC holds 35% of portfolio"
        }
    ]
}
```

---

## DEPLOYMENT CONFIGURATION

### Vercel Production Settings

**File:** `config/settings_production.py`

#### 1. Database Configuration (Lines 89-107)

```python
# PostgreSQL via Neon.tech
DATABASE_URL = os.environ.get("DATABASE_URL")
DATABASES = {
    "default": dj_database_url.parse(DATABASE_URL, conn_max_age=600)
}
```

#### 2. Static Files (Lines 63-68)

```python
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
STATICFILES_STORAGE = "whitenoise.storage.StaticFilesStorage"
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = True
```

#### 3. Security Settings (Lines 223-245)

```python
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
CSRF_TRUSTED_ORIGINS = ["https://*.vercel.app"]
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = False  # Vercel handles SSL
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
```

#### 4. Authentication (Lines 143-221)

```python
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "SCOPE": ["profile", "email"],
        "AUTH_PARAMS": {"access_type": "online"},
    }
}
```

#### 5. Cold Start Resilience (api/index.py:27-54)

```python
try:
    application = get_wsgi_application()
    logger.info("Django WSGI application loaded successfully")
except Exception as e:
    def application(environ, start_response):
        return error_json_response(e)
```

---

## CODE FLOW EXAMPLES

### Example 1: Dashboard Request

**Flow:** Browser → `/dashboard/` → `views.dashboard_view()` → Bridge → Evaluator

```python
# portfolio/views.py:56-81
@login_required
def dashboard_view(request):
    portfolio = _get_or_create_portfolio(request.user)
    
    # Bridge: Convert Django models to analytics objects
    analytics_p, score_result, alerts, asset_cards = PortfolioAnalyticsBridge.evaluate(portfolio)
    
    # Prepare chart data
    cat_shares = analytics_p.category_shares()
    chart_labels = [cat.replace("_", " ").title() for cat in cat_shares.keys()]
    chart_data = [float(val * Decimal("100")) for val in cat_shares.values()]
    
    return render(request, "portfolio/dashboard.html", {
        "total_value": analytics_p.total_value(),
        "cost_basis": analytics_p.total_cost_basis(),
        "total_gain": analytics_p.total_gain(),
        "score_result": score_result,
        "alerts": alerts,
        "asset_cards": asset_cards,
        "chart_labels": chart_labels,
        "chart_data": chart_data,
    })
```

### Example 2: Adding a New Asset

**Flow:** Browser → POST `/assets/add/stock/` → `views.asset_create_view()`

```python
# portfolio/views.py:405-451
@login_required
def asset_create_view(request, asset_type):
    portfolio = _get_or_create_portfolio(request.user)
    
    form_mapping = {
        "stock": (StockForm, "Stock"),
        "bond": (BondForm, "Bond"),
        "fund": (FundForm, "Mutual Fund"),
        "cash": (CashAccountForm, "Cash"),
        "gold": (GoldForm, "Gold"),
        "realestate": (RealEstateForm, "Real Estate"),
    }
    
    if request.method == "POST":
        form = form_class(request.POST)
        if form.is_valid():
            asset = form.save(commit=False)
            asset.portfolio = portfolio
            asset.save()
            
            # Create initial valuation (append-only)
            AssetValuation.objects.create(
                asset=asset,
                valuation_date=asset.purchase_date,
                value=asset.cost_basis,
                source=AssetValuation.Source.MANUAL,
                notes="Initial acquisition valuation",
            )
            return redirect("dashboard")
```

### Example 3: Market Data Sync

**Flow:** Browser → POST `/api/market/sync/` → `api_market.MarketSyncAPIView.post()`

```python
# portfolio/api_market.py (simplified)
class MarketSyncAPIView(APIView):
    def post(self, request):
        portfolio = Portfolio.objects.get(user=request.user)
        
        fetcher = PakistaniMarketDataFetcher()
        result = fetcher.sync_portfolio_market_prices()
        
        return Response({
            "success": True,
            "synced_count": result.synced_count,
            "failed_count": result.failed_count,
            "timestamp": timezone.now().isoformat()
        })
```

---

## KEY DESIGN DECISIONS

### 1. Separation: Django ORM vs Analytics Engine

**Rationale:** Pure Python analytics are testable without database mocks.

**Pattern:** Bridge pattern (portfolio/bridge.py)

```python
# portfolio/bridge.py
def to_analytics_portfolio(portfolio):
    """Convert Django models to pure Python analytics objects"""
    assets = [self._convert_asset(a) for a in portfolio.assets.all()]
    return Portfolio(assets=assets)
```

### 2. Decimal for Financial Calculations

**File:** `analytics/base.py`, `analytics/evaluator.py`

```python
from decimal import Decimal

price = Decimal("1234.56")  # Exact
# vs float price = 1234.56  # Rounding error possible
```

### 3. Multi-table Inheritance for Assets

**Rationale:** Each asset type needs type-specific fields.

```python
# Django creates separate tables:
# portfolio_asset (common fields: name, quantity, cost_basis)
# portfolio_stock (specific: ticker, latest_price)
# portfolio_bond (specific: face_value, price_percent)
# portfolio_fund (specific: fund_code, latest_nav)
```

### 4. Append-only Valuation History

**Rationale:** Never lose historical valuations; enable audit trail.

```python
# portfolio/models.py - AssetValuation
class AssetValuation(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE)
    valuation_date = models.DateField()
    value = models.DecimalField(max_digits=15, decimal_places=2)
    source = models.CharField(max_length=20)  # manual, psx, mufap, etc.
    notes = models.TextField(blank=True)
```

### 5. Fallback Chain for Market Data

**Rationale:** Providers can fail; portfolio must always have a value.

```python
PROVIDER_CHAIN = {
    "stock": ["psx"],         # Primary: PSX API
    # If PSX fails → use latest valuation from AssetValuation
}
```

---

## TESTING STRATEGY

### Test Organization

```
tests/
├── conftest.py              # pytest fixtures
├── test_analytics/
│   ├── test_evaluator.py    # Health score calculations
│   ├── test_analyzers.py    # ROI, HHI, CAGR
│   └── test_assets.py       # Asset value calculations
├── test_portfolio/
│   ├── test_models.py       # Model validations
│   └── test_views.py        # View integration tests
└── test_market_providers/
    ├── test_psx_provider.py
    └── test_market_sync.py
```

### Example Test (analytics/evaluator.py)

```python
def test_profitability_score_calculation():
    """Score = (annual_return - 0) / (12 - 0) * 100"""
    portfolio = create_portfolio_with_values([
        ("stock", 50000, 45000),  # 11.1% gain
        ("bond", 30000, 30000),   # 0% gain
        ("cash", 20000, 20000),   # 0% gain
    ])
    result = evaluator.evaluate_portfolio(portfolio)
    assert result.profitability == pytest.approx(50, abs=1)
```

---

## Q&A PREPARATION

### Technical Questions

**Q: Why Decimal instead of float?**
A: `0.1 + 0.2 = 0.30000000000000004` (float) vs `Decimal('0.1') + Decimal('0.2') = Decimal('0.30')`

**Q: How many database queries for health score?**
A: 15 queries maximum via `PortfolioAnalyticsBridge.evaluate()`, cached via `select_related()` and `prefetch_related()`.

**Q: What happens when all market providers fail?**
A: Uses stale valuation from `AssetValuation` table, logs error, generates "Provider Failure" alert.

### Architecture Questions

**Q: Why multi-table inheritance for assets?**
A: Each asset type needs specific fields: Stock needs ticker, Bond needs coupon_rate, etc.

**Q: How is liquidity defined?**
A: Liquid assets = stocks, funds, cash. Non-liquid = bonds, gold, real estate, land.

**Q: Cold start handling?**
A: `api/index.py` try/except fallback handler, `settings_production.py` SECRET_KEY/DATABASE_URL graceful degradation.

### Deployment Questions

**Q: How to set up Neon.tech PostgreSQL?**
A: Create Neon project → Configure DATABASE_URL environment variable → Add to Vercel environment variables.

**Q: Google OAuth setup?**
A: Google Cloud Console → OAuth 2.0 Client ID/Secret → Vercel environment variables.

**Q: Static files on Vercel?**
A: WhiteNoise middleware handles static file serving in serverless environment.

---

## APPENDIX: Critical File Reference

| Component | File | Lines |
|-----------|------|-------|
| Database Config | `config/settings_production.py` | 89-107 |
| WSGI Entry | `api/index.py` | 27-54 |
| Asset Models | `portfolio/models.py` | 41-267 |
| Health Score | `analytics/evaluator.py` | 112-208 |
| Market Sync | `portfolio/market_sync.py` | 238-303 |
| Provider Chain | `portfolio/market_sync.py` | 54-64 |
| Bridge | `portfolio/bridge.py` | 1-250 |
| Dashboard View | `portfolio/views.py` | 56-81 |
| URL Routes | `portfolio/urls.py` | 1-34 |
| Password Quote DTO | `market_providers/base.py` | 93-128 |
| Score Settings | `analytics/evaluator.py` | 12-37 |

---

*This guide provides comprehensive documentation for classroom presentation. Each section can be expanded with code examples and diagrams as needed for your presentation.*