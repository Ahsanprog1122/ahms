# Quick Reference: Key Files & Line Numbers

## 🗂️ Essential Files for Classroom Demo

### Backend Models
| File | Lines | Purpose |
|------|-------|---------|
| `portfolio/models.py` | 1-300 | Asset Portfolio, Stock, Bond, Fund, Cash, Gold, RealEstate models |
| `portfolio/models.py` | 41-267 | Asset multi-table inheritance structure |
| `portfolio/models.py` | 270+ | Supporting models: AssetValuation, Transaction, Income, HealthAssessment |

### Analytics Engine (Pure Python)
| File | Lines | Purpose |
|------|-------|---------|
| `analytics/base.py` | 12-28 | AssetValuation dataclass |
| `analytics/base.py` | 31-80 | Transaction & Income classes |
| `analytics/base.py` | 97-179 | Asset abstract base class |
| `analytics/assets.py` | 1-120 | Stock, Bond, MutualFund, CashAsset, Gold current_value() implementations |
| `analytics/assets.py` | 121-205 | RealEstate, Land valuations |
| `analytics/portfolio.py` | 1-63 | Portfolio.total_value(), category_shares(), liquid_share() |
| `analytics/analyzers.py` | 1-50 | FinancialAnalyzer: ROI, CAGR, FIFO |
| `analytics/analyzers.py` | 51-95 | RiskAnalyzer: HHI, largest holding |
| `analytics/evaluator.py` | 12-37 | ScoreSettings weight configuration |
| `analytics/evaluator.py` | 112-208 | evaluate_portfolio() - 6-dimension health scoring |
| `analytics/recommendations.py` | 1-101 | Alert generation for portfolio issues |

### Bridge Pattern
| File | Lines | Purpose |
|------|-------|---------|
| `portfolio/bridge.py` | 1-80 | PortfolioAnalyticsBridge class definition |
| `portfolio/bridge.py` | 100-180 | to_analytics_portfolio() conversion methods |
| `portfolio/bridge.py` | 182-250 | _convert_asset() type mapping, evaluate() method |

### Market Data Synchronization
| File | Lines | Purpose |
|------|-------|---------|
| `portfolio/market_sync.py` | 1-60 | Provider chain configuration |
| `portfolio/market_sync.py` | 170-200 | fetch_price_for_asset() - single asset pricing |
| `portfolio/market_sync.py` | 238-303 | sync_portfolio_prices() - bulk sync |
| `portfolio/market_providers/base.py` | 1-75 | MarketDataProviderBase abstract class |
| `portfolio/market_providers/base.py` | 78-128 | PriceQuote dataclass |
| `portfolio/market_providers/psx_provider.py` | 1-185 | PSX stock price fetching with fallback |

### Views
| File | Lines | Purpose |
|------|-------|---------|
| `portfolio/views.py` | 48-54 | _get_or_create_portfolio() helper |
| `portfolio/views.py` | 56-81 | dashboard_view - main health score display |
| `portfolio/views.py` | 84-108 | asset_list_view - inventory screen |
| `portfolio/views.py` | 111-134 | portfolio_analysis_view - allocation charts |
| `portfolio/views.py` | 137-150 | health_score_detail_view - 6-dimension breakdown |
| `portfolio/views.py` | 153-166 | alerts_list_view - recommendations |
| `portfolio/views.py` | 169-199 | reports_view - PDF/CSV generation |
| `portfolio/views.py` | 405-451 | asset_create_view - add/edit assets |
| `portfolio/views.py` | 335-382 | settings_view - weight configuration |
| `portfolio/views.py` | 232-249 | _parse_scoring_weights() - weight validation |

### API Endpoints
| File | Lines | Purpose |
|------|-------|---------|
| `portfolio/api.py` | 1-64 | PortfolioHealthAPIView - REST health endpoint |
| `portfolio/api_market.py` | 1-100 | MarketSyncAPIView - sync endpoint |
| `portfolio/api_snapshots.py` | 1-80 | LatestPriceAPIView, MarketPriceHistoryAPIView |
| `portfolio/urls.py` | 1-34 | URL routing table |

### Configuration
| File | Lines | Purpose |
|------|-------|---------|
| `config/settings.py` | 1-150 | Development settings |
| `config/settings_production.py` | 1-70 | Production middleware & static files |
| `config/settings_production.py` | 89-107 | Neon PostgreSQL DATABASE_URL |
| `config/settings_production.py` | 143-221 | Allauth + Google OAuth config |
| `api/index.py` | 1-54 | Vercel WSGI entry point with error handling |

### Market Data Models
| File | Lines | Purpose |
|------|-------|---------|
| `market_data/models.py` | 1-100+ | MarketDataProvider, AssetPriceMapping, MarketPriceSnapshot |

---

## 🔍 Quick Lookups

### "Where is the health score calculated?"
**Answer:** `analytics/evaluator.py:112-208` in `AssetHealthEvaluator.evaluate_portfolio()`

### "Where do we fetch PSX stock prices?"
**Answer:** `portfolio/market_providers/psx_provider.py:1-185`

### "How do we convert a Django Stock model to analytics Stock?"
**Answer:** `portfolio/bridge.py:100-120` in `_convert_asset()`

### "What validates the scoring weights sum to 100%?"
**Answer:** `portfolio/views.py:232-249` in `_parse_scoring_weights()`

### "Where are the database models defined?"
**Answer:** `portfolio/models.py:41-267` for Asset hierarchy

### "How does cold start error handling work?"
**Answer:** `api/index.py:27-54` try/except with fallback WSGI handler

### "Where is the HHI calculation?"
**Answer:** `analytics/analyzers.py:51-95` in `RiskAnalyzer.calculate_hhi()`

### "Where do we store price history?"
**Answer:** `portfolio/models.py` - `MarketPriceSnapshot` model, populated by `market_sync.py`

---

## 📊 Key Formulas (with file references)

| Formula | Implementation Location |
|---------|------------------------|
| `current_value = quantity × latest_price` | `analytics/assets.py:14` (Stock) |
| `total_value = Σ asset.current_value()` | `analytics/portfolio.py:3-5` |
| `HHI = Σ (category_share)²` | `analytics/analyzers.py:58-75` |
| `Profitability Score = (roi - 0)/(12-0) × 100` | `analytics/evaluator.py:152-157` |
| `Risk Score = (0.60 - largest_holding)/0.40 × 100` | `analytics/evaluator.py:167-173` |
| `Liquid Share = liquid_value / total_value` | `analytics/portfolio.py:31-34` |
| `Income Yield = annual_income / total_value` | Calculated inline in evaluator |

---

## 🧪 Testing Coverage

| Test File | Lines Covered | Purpose |
|-----------|---------------|---------|
| `tests/test_analytics/test_evaluator.py` | Lines 112-208 | Health score correctness |
| `tests/test_analytics/test_analyzers.py` | Lines 51-95 | HHI, ROI, CAGR |
| `tests/test_analytics/test_assets.py` | Lines 1-205 | Asset value calculations |

---

## 🚀 Vercel Deployment Checkpoints

1. **Environment Variables (Vercel Dashboard → Settings → Environment Variables)**
   - `SECRET_KEY` - Django secret (generate with `python -c "import secrets; print(secrets.token_urlsafe())"`)
   - `DATABASE_URL` - From Neon.tech connection string
   - `GOOGLE_CLIENT_ID` - From Google Cloud Console OAuth 2.0
   - `GOOGLE_CLIENT_SECRET` - From Google Cloud Console OAuth 2.0
   - `CSRF_TRUSTED_ORIGINS` - `https://*.vercel.app`

2. **Key Settings in `config/settings_production.py`**
   - Line 64-68: WhiteNoise middleware for static files
   - Line 89-107: PostgreSQL via DATABASE_URL parsing
   - Line 225-232: CSRF trusted origins for Vercel
   - Line 233-236: Secure session cookies

3. **Error Handling**
   - `api/index.py:27-54` - Graceful Django load failures
   - `config/settings_production.py:14-21` - SECRET_KEY fallback

---

## 📱 Frontend Templates (for UI walkthrough)

| Template | Location | Data Source |
|----------|----------|-------------|
| `dashboard.html` | `templates/portfolio/` | `views.py:56-81` |
| `asset_list.html` | `templates/portfolio/` | `views.py:84-108` |
| `health_score_detail.html` | `templates/portfolio/` | `views.py:137-150` |
| `alerts_list.html` | `templates/portfolio/` | `views.py:153-166` |
| `portfolio_analysis.html` | `templates/portfolio/` | `views.py:111-134` |
| `settings_view.html` | `templates/portfolio/` | `views.py:335-382` |