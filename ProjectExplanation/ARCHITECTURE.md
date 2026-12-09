# AHMS Architecture Diagrams

## System Architecture Overview

Below is a detailed architecture diagram for classroom presentation. The diagram below can be exported as an image for slides.

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                                USER'S BROWSER                                   │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────┐ │
│  │   DASHBOARD     │  │  ASSET DETAIL │  │  HEALTH SCORE   │  │   REPORTS   │ │
│  │  (Chart.js)     │  │               │  │    BREAKDOWN    │  │  PDF/CSV    │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘  └─────────────┘ │
│         ▲                    ▲                    ▲                    ▲          │
│         │ HTTP API           │ HTTP API           │ HTTP API           │ HTTP POST │
└─────────┼────────────────────┼────────────────────┼────────────────────┼───────────┘
          │                    │                    │                    │
┌─────────▼────────────────────▼────────────────────▼────────────────────▼─────────┐
│                           DJANGO WEB SERVER                                         │
│  ┌─────────────────────────────────────────────────────────────────────────────┐   │
│  │  portfolio/views.py                                                         │   │
│  │  - dashboard_view()        ← PortfolioAnalyticsBridge.evaluate()          │   │
│  │  - asset_list_view()       ← Renders portfolio.html                        │   │
│  │  - health_score_detail_view() ← 6-dimension score display                  │   │
│  │  - alerts_list_view()      ← Recommendations & warnings                    │   │
│  │  - asset_create_view()     ← Forms for 6 asset types                        │   │
│  │  - settings_view()         ← Weight configuration                           │   │
│  └─────────────────────────────────────────────────────────────────────────────┘   │
│                        │                                                        │
│                        │ Django Model QuerySet                                   │
│                        ▼                                                        │
│  ┌─────────────────────────────────────────────────────────────────────────────┐   │
│  │                       portfolio/bridge.py                                   │   │
│  │                                                                             │   │
│  │   Django ORM Models              →           Pure Python Objects            │   │
│  │  (relational, tested)            │         (OOP, unit-tested)               │   │
│  │  ──────────────────── Bridge ────┼─── evaluates() ────────────────────────│   │
│  │                                                                             │   │
│  └─────────────────────────────────────────────────────────────────────────────┘   │
│                        │                                                        │
│                        │ AssetHealthEvaluator.evaluate()                         │
│                        ▼                                                        │
│  ┌─────────────────────────────────────────────────────────────────────────────┐   │
│  │                       analytics/evaluator.py                                │   │
│  │                                                                             │   │
│  │   ┌─────────────────────────────────────────────────────────────────────┐   │   │
│  │   │  SCORE FORMULAS (each dimension):                                   │   │   │
│  │   │                                                                     │   │   │
│  │   │  Profitability: (annualized_return - 0) / (12 - 0) × 100           │   │   │
│  │   │  Diversification: (1 - HHI) / 0.8 × 100                            │   │   │
│  │   │  Liquidity: liquid_share / 0.50 × 100                              │   │   │
│  │   │  Risk: (0.60 - largest_holding_share) / 0.40 × 100                 │   │   │
│  │   │  Growth: growth_12m / 10 × 100                                     │   │   │
│  │   │  Income: income_yield / 4 × 100                                   │   │   │
│  │   │                                                                     │   │   │
│  │   │  TOTAL = p×0.25 + d×0.20 + l×0.15 + r×0.15 + g×0.15 + i×0.10     │   │   │
│  │   └─────────────────────────────────────────────────────────────────────┘   │   │
│  │                                                                             │   │
│  │  analytics/analyzers.py: ROI, CAGR, HHI, FIFO calculations                │   │
│  │  analytics/recommendations.py: Alert generation                             │   │
│  └─────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                   │
│  ┌─────────────────────────────────────────────────────────────────────────────┐   │
│  │                   portfolio/market_sync.py                                    │   │
│  │                                                                             │   │
│  │   sync_portfolio_prices()                                                   │   │
│  │   ┌─────────────────────────────────────────────────────────────────────┐   │   │
│  │   │  FALLBACK CHAIN: Primary → Secondary → Stale (last known price)   │   │   │
│  │   │                                                                    │   │   │
│  │   │  Asset Type     → Provider Chain                                    │   │   │
│  │   │  ────────────────────────────────────────────────────────────────  │   │   │
│  │   │  Stock          → PSX (primary)                                     │   │   │
│  │   │  Fund           → MUFAP                                             │   │   │
│  │   │  Gold           → Gold API                                          │   │   │
│  │   │  Cash           → USD/PKR Forex                                     │   │   │
│  │   │  Bond           → Bond provider                                     │   │   │
│  │   │  Real Estate    → Manual (user-entered)                             │   │   │
│  │   └─────────────────────────────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                        DATABASE: POSTGRESQL (NEON.TECH)                             │
│                                                                                   │
│  Tables:                                                                          │
│  ──────────────────────────────────────────────────────────────────────────────── │
│  ┌────────────────────────────────────────────────────────────────────────────┐ │
│  │ assets                                                                     │ │
│  │   └── asset_ptr_id, name, quantity, cost_basis, purchase_date             │ │
│  │   └── stock_ticker, stock_latest_price                                   │ │
│  │   └── bond_face_value, bond_price_percent                                 │ │
│  │   └── fund_code, fund_latest_nav                                         │ │
│  │                                                                      ◄─ Multi-table inheritance          │
│  └────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                   │
│  ┌────────────────────────────────────────────────────────────────────────────┐ │
│  │ assetvaluations                                                              │ │
│  │   └── id, asset_id, valuation_date, value, source, notes                   │ │
│  │                                                                      ◄─ Append-only                 │
│  └────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                   │
│  ┌────────────────────────────────────────────────────────────────────────────┐ │
│  │ transactions                                                                 │ │
│  │   └── id, asset_id, transaction_type, date, quantity, price, fees            │ │
│  └────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                   │
│  ┌────────────────────────────────────────────────────────────────────────────┐ │
│  │ incomes                                                                      │ │
│  │   └── id, asset_id, income_type, received_date, amount, tax_deducted        │ │
│  └────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                   │
│  ┌────────────────────────────────────────────────────────────────────────────┐ │
│  │ healthassessments                                                            │ │
│  │   └── id, portfolio_id, total_score, scored_at, dimension_scores (JSON)      │ │
│  └────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                   │
│  ┌────────────────────────────────────────────────────────────────────────────┐ │
│  │ marketpricesnapshots                                                         │ │
│  │   └── id, asset_id, price, change_abs, change_pct, fetched_at, source        │ │
│  └────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Component Interaction Flow

### 1. User Dashboard Request
```
Browser → GET /dashboard/ → views.dashboard_view()
    ↓
_portfolio = get_or_create_portfolio(user)
analytics_p, score_result, alerts, cards = PortfolioAnalyticsBridge.evaluate(portfolio)
    ↓
return render("dashboard.html", {...score_result, alerts, chart_data...})
```

### 2. Health Score Calculation (Core Logic)
```
views.dashboard_view()
    ↓
bridge.evaluate(portfolio)
    ↓
bridge.to_analytics_portfolio(portfolio)  ← Converts 15 Django queries
    ↓
evaluator.evaluate_portfolio(analytics_p)
    ├── profitability = (roi - 0)/(12-0) × 100
    ├── diversification = (1 - hhi)/0.8 × 100
    ├── liquidity = liquid_share/0.50 × 100
    ├── risk = (0.60 - largest)/0.40 × 100
    ├── growth = growth_12m/10 × 100
    ├── income = yield/4 × 100
    └── total = p×0.25 + d×0.20 + l×0.15 + r×0.15 + g×0.15 + i×0.10
    ↓
return (AnalyticsPortfolio, HealthScoreResult, [Alert], [AssetCard])
```

### 3. Market Data Sync
```
Browser → POST /api/market/sync/ → api_market.MarketSyncAPIView.post()
    ↓
fetcher = PakistaniMarketDataFetcher()
fetcher.sync_portfolio_market_prices()
    ↓
for asset in portfolio.assets.all():
    provider = get_provider_for_asset_type(asset.category)  ← Line 54-64
    identifier = get_market_identifier(asset)
    quote = provider.fetch_price(identifier)  ← Try primary → fallback → stale
    snapshot = MarketPriceSnapshot.objects.create(price=quote.price, ...)
    asset.latest_price = quote.price
    asset.save()
    AssetValuation.objects.create(asset=asset, value=quote.price, ...)
```

### 4. Adding a New Stock
```
Browser → POST /assets/add/stock/ → views.asset_create_view()
    ↓
form = StockForm(request.POST)
if form.is_valid():
    asset = form.save(commit=False)
    asset.portfolio = portfolio
    asset.save()
    AssetValuation.objects.create(
        asset=asset,
        valuation_date=asset.purchase_date,
        value=asset.cost_basis,
        source="manual"
    )
```

---

## Key Design Decisions Explained

### 1. Why Separate Analytics Engine?
- **Testability**: Pure Python can be tested without mocking Django
- **Maintainability**: Financial formulas are isolated from framework code
- **Reusability**: Could power mobile app, CLI, or other frontends

### 2. Why Decimal for Money?
- Binary floating-point cannot exactly represent decimal values
- $0.10 + $0.20 might equal $0.30000000000000004
- Decimal ensures financial accuracy

### 3. Why Append-Only for Prices?
- Historical integrity: Never lose past valuations
- Audit trail: Know exact value on any date
- Enables accurate gain calculations

### 4. Why Fallback in Market Sync?
- Pakistani markets can have temporary outages
- Users need portfolio values even when providers down
- Stale data better than no data

### 5. Why 6-Dimension Scoring?
- Comprehensive view of portfolio health
- Each dimension addresses a different risk/return factor
- Weighted based on typical investor priorities
- Bands provide actionable guidance

---

## Error Handling Patterns

### Market Provider Failure
```python
# market_sync.py:170-200
try:
    quote = provider.fetch_price(identifier)
except Exception as e:
    # Log error but continue
    logger.warning(f"Provider {provider.name} failed: {e}")
    # Use stale valuation instead
    quote = latest_valuation.to_price_quote()
    Alert.objects.create(type="provider_failure", asset=asset)
```

### Vercel Cold Start
```python
# api/index.py:27-35
try:
    application = get_wsgi_application()
except Exception as e:
    def application(environ, start_response):
        return error_json_response(e)
```

---

## Testing Strategy

### Unit Tests (tests/test_analytics/)
```python
# test_evaluator.py
def test_health_score_moderate_portfolio():
    """Portfolio with 63 score should be 'Moderately Healthy'"""
    portfolio = create_portfolio_with_values([
        ("stock", 50000, 45000),  # 11.1% gain
        ("bond", 30000, 30000),    # 0% gain
        ("cash", 20000, 20000),    # 0% gain
    ])
    result = evaluator.evaluate_portfolio(portfolio)
    assert result.total == pytest.approx(63, abs=1)
    assert result.band == "moderate"
```

### Integration Tests (tests/test_views.py)
```python
def test_dashboard_renders_with_health_score(client, portfolio):
    response = client.get("/dashboard/")
    assert response.status_code == 200
    assert b"Health Score" in response.content
    assert b"Healthy" in response.content or b"Moderate" in response.content
```

---

## Environment Variables (Vercel)

| Variable | Source | Required |
|----------|--------|----------|
| `SECRET_KEY` | Python secrets.token_urlsafe() | Yes |
| `DATABASE_URL` | Neon.tech connection string | Yes |
| `GOOGLE_CLIENT_ID` | Google Cloud OAuth 2.0 | Yes |
| `GOOGLE_CLIENT_SECRET` | Google Cloud OAuth 2.0 | Yes |
| `CSRF_TRUSTED_ORIGINS` | `https://*.vercel.app` | Yes |
| `BASE_CURRENCY` | "PKR" | No (defaults to PKR) |

---

## Class Presentation Tips

### 30-Second Elevator Pitch
"AHMS is a portfolio health management system that scores investments across 6 dimensions (profitability, diversification, liquidity, risk, growth, income) to give users a 0-100 health score with actionable recommendations."

### 5-Minute Walkthrough Order
1. Dashboard: Show health score, asset allocation chart
2. Health Score Detail: Explain 6 dimensions with weights
3. Add Asset: Demonstrate stock/bond/fund entry form
4. Market Sync: Show price refresh with fallback
5. Reports: Generate PDF/CSV export

### What to Say About Database
"The system uses PostgreSQL via Neon.tech for production. Key insight: it uses multi-table inheritance so each asset type (Stock, Bond, Fund, Gold, Cash, Real Estate) has its own table with type-specific columns, while sharing common fields through the base Asset model."

### What to Say About Data Flow
"When you click 'Sync Market Data', the system tries the primary provider (PSX for stocks), falls back to secondary if needed, and if all fail, uses the last known price. This ensures you always see portfolio values."

---

*This architecture document includes all visual diagrams for classroom presentation. The main README.md and QuickReference.md files contain the essential technical details for Q&A.