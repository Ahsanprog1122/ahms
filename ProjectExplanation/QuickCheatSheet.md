# AHMS - 1-Page Class Presentation Cheat Sheet

## 🎯 What is AHMS?
**Asset Health Management System** - Evaluates Pakistani portfolios (stocks, bonds, funds, gold, cash, real estate) across 6 dimensions for a 0-100 health score.

---

## 🧮 The 6 Health Dimensions

| Dimension | Weight | Target | Formula |
|-----------|--------|--------|---------|
| 💰 Profitability | 25% | 12% return | `(return - 0)/(12-0) × 100` |
| 📊 Diversification | 20% | HHI < 0.8 | `(1 - HHI)/0.8 × 100` |
| 💧 Liquidity | 15% | 50% liquid | `liquid_share/0.50 × 100` |
| ⚠️ Risk | 15% | 1 holder > 20% | `(0.60 - largest)/0.40 × 100` |
| 📈 Growth | 15% | 10% p.a. | `growth/10 × 100` |
| 💵 Income | 10% | 4% yield | `yield/4 × 100` |

**Total** = Σ(score × weight) = 0-100 scale

**Band**: Healthy (80+) | Moderate (60-79) | Needs Work (40-59) | Weak (<40)

---

## 🔑 Key Files (Line Numbers)

| Component | File | Lines |
|-----------|------|-------|
| **Models** | `portfolio/models.py` | 41-267 |
| **Health Score** | `analytics/evaluator.py` | 112-208 |
| **Asset Bridge** | `portfolio/bridge.py` | 1-250 |
| **Market Sync** | `portfolio/market_sync.py` | 238-303 |
| **PSX Provider** | `market_providers/psx_provider.py` | 1-185 |
| **Dashboard View** | `portfolio/views.py` | 56-81 |
| **Production Settings** | `config/settings_production.py` | 89-107, 225-236 |

---

## 🔄 Data Flow: Add Asset → Health Score

```
1. User fills form → views.py:405-451
2. Form creates Stock/Bond/etc. model
3. AssetValuation created (append-only)
4. User visits dashboard
5. views.py:56-81 calls PortfolioAnalyticsBridge.evaluate()
6. bridge.py:100-180 converts to analytics objects
7. evaluator.py:112-208 scores portfolio
8. ScoreResult returned with 6 dimension scores
```

---

## 📡 Market Data Sync Flow

```
User clicks "Sync Market Data"
        ↓
api_market.py → portfolio/market_sync.py
        ↓
For each asset:
   GET provider: asset_type → PROVIDER_CHAIN (line 54-64)
   CALL provider.fetch_price() → psx_provider.py:1-185
   IF fail → use stale valuation (fallback)
   SAVE MarketPriceSnapshot (append-only)
        ↓
Update asset.latest_price/lately_nav
Create new AssetValuation (append-only)
Generate alerts for changes
```

---

## 🐍 Analytics Engine Architecture

**Design Principle**: Pure Python, NO Django imports

```
portfolio/bridge.py
    ↓ converts ↓
analytics/assets.py ── Stock ── current_value() = qty × latest_price
analytics/assets.py ── Bond ── current_value() = qty × face × (price/100)
analytics/assets.py ── RealEstate ── ← from latest_valuation()
analytics/portfolio.py ── category_shares()
analytics/analyzers.py ── HHI, ROI, CAGR, FIFO
analytics/evaluator.py ── 6-dim health score
analytics/recommendations.py ── Alert generation
```

---

## 🚀 Vercel + Neon Deployment

**Settings in `config/settings_production.py`:**

```python
# Line 64-68: WhiteNoise for static files
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
STATICFILES_STORAGE = "whitenoise.storage.StaticFilesStorage"

# Line 89-97: Neon PostgreSQL
DATABASE_URL = os.environ.get("DATABASE_URL")
DATABASES = {"default": dj_database_url.parse(DATABASE_URL, conn_max_age=600)}

# Line 225-236: Security
CSRF_TRUSTED_ORIGINS = ["https://*.vercel.app"]
SESSION_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = False  # Vercel handles SSL
```

---

## ⚠️ Common Q&A

**Q: Why Decimal for money?**  
A: `0.1 + 0.2 = 0.30000000000000004` (float) vs `Decimal('0.1') + Decimal('0.2') = Decimal('0.30')`

**Q: What if market data is down?**  
A: Uses stale valuation from `AssetValuation` table, logs error, generates "Provider Failure" alert

**Q: Why multi-table inheritance for Assets?**  
A: Each asset type needs specific fields: Stock needs ticker, Bond needs coupon_rate, etc.

**Q: How test the analytics?**  
A: Pure Python = can test without database. Test ROI, HHI, scores independently with pytest.

**Q: Cold start resilience?**  
A: `api/index.py:27-54` has try/except fallback handler. `settings_production.py:14-21` has SECRET_KEY fallback.

---

## 📁 Folder Structure for Reference

```
AHMS/
├── config/
│   ├── settings.py              # Dev settings
│   └── settings_production.py   # Vercel + Neon (KEY FILE)
├── accounts/                    # Django auth + Allauth
├── portfolio/
│   ├── models.py                # 6 asset types + history
│   ├── views.py                 # All HTML screens
│   ├── api*.py                  # REST API endpoints
│   ├── bridge.py                # Django ↔ Analytics bridge
│   └── market_sync.py           # Market data sync
├── analytics/                   # Pure Python engine
│   ├── assets.py                # Stock, Bond, etc. classes
│   ├── portfolio.py             # Portfolio aggregation
│   ├── analyzers.py             # ROI, HHI, CAGR
│   ├── evaluator.py             # 6-dim health score ← HEART
│   └── recommendations.py       # Alerts
├── market_data/
│   ├── market_providers/        # PSX, MUFAP, Gold, etc.
│   └── models.py                # Price snapshot tables
├── reports/
│   └── services.py              # PDF/CSV generation
└── api/index.py                 # Vercel entry point
```

---

## 📞 Questions?

**Core Files to Remember:**
- `analytics/evaluator.py` - The brain (health scoring)
- `analytics/analyzers.py` - The calculator (HHI, ROI)
- `portfolio/models.py` - The data (6 asset types)
- `portfolio/market_sync.py` - The fetcher (PSX, MUFAP)
- `portfolio/bridge.py` - The converter (Django → Analytics)
- `config/settings_production.py` - The deploy (Neon, Vercel)

---

*Presented for classroom demonstration - AHMS tracks Pakistani portfolios in PKR with actionable health insights*