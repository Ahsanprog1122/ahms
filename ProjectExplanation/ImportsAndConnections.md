# AHMS - Imports & Connections Catalog
## Comprehensive Reference for Database Connections, Imports, and Core Logic

---

## 📦 1. DATABASE CONNECTION SETUP

### Primary Database Configuration
**File:** `config/settings_production.py` (Lines 89-107)

```python
# PostgreSQL via Neon.tech - Production
import dj_database_url

DATABASE_URL = os.environ.get("DATABASE_URL")
if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(DATABASE_URL, conn_max_age=600)
    }
else:
    # Fallback for debugging
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:"
        }
    }
```

### Development Database
**File:** `config/settings.py`

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
```

---

## 🔌 2. CRITICAL IMPORTS BY MODULE

### config/settings_production.py
```python
import os                   # Environment variables
from pathlib import Path    # Path handling
import dj_database_url      # Database URL parsing (Neon.tech)
import sys                  # Fallback key generation
import warnings             # OAuth configuration warnings
```

### api/index.py (Vercel Entry Point)
```python
import os                   # Settings module selection
import sys                  # Path manipulation
import json                 # Error response formatting
import logging              # Vercel logging
from django.core.wsgi import get_wsgi_application  # WSGI app factory
```

### portfolio/models.py
```python
from django.db import models           # ORM models
from django.contrib.auth.models import User  # User model
from decimal import Decimal              # Financial calculations
from django.core.validators import MinValueValidator, MaxValueValidator
from datetime import date, datetime
import uuid                          # UUID fields
```

---

### portfolio/models.py - Asset Inheritance Hierarchy (Lines 41-267)

```python
# Base abstract asset model
class Asset(models.Model):
    """Abstract base for all asset types with multi-table inheritance"""
    name = models.CharField(max_length=150)
    quantity = models.DecimalField(max_digits=15, decimal_places=4)
    cost_basis = models.DecimalField(max_digits=15, decimal_places=2)
    purchase_date = models.DateField()
    purchase_price = models.DecimalField(max_digits=15, decimal_places=4)
    costs = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    category = models.CharField(max_length=50)
    is_liquid = models.BooleanField(default=False)
    latest_price = models.DecimalField(max_digits=15, decimal_places=4, null=True, blank=True)
    
    class Meta:
        abstract = False  # Concrete model - multi-table inheritance

# Child models inherit and extend
class Stock(Asset):
    ticker = models.CharField(max_length=10)
    latest_price = models.DecimalField(max_digits=15, decimal_places=4)
    
    class Meta:
        abstract = False

class Bond(Asset):
    face_value = models.DecimalField(max_digits=15, decimal_places=2)
    price_percent = models.DecimalField(max_digits=5, decimal_places=2)
    coupon_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True)

class Fund(Asset):
    fund_code = models.CharField(max_length=20)
    latest_nav = models.DecimalField(max_digits=15, decimal_places=4)

class CashAccount(Asset):
    bank_name = models.CharField(max_length=100)
    balance = models.DecimalField(max_digits=15, decimal_places=2)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)

class Gold(Asset):
    unit_type = models.CharField(max_length=10, choices=[('tola', 'Tola'), ('gram', 'Gram')])
    latest_unit_price = models.DecimalField(max_digits=15, decimal_places=4)

class RealEstate(Asset):
    property_type = models.CharField(max_length=50, choices=PROPERTY_TYPE_CHOICES)
    area_size = models.DecimalField(max_digits=10, decimal_places=2)
    location = models.CharField(max_length=200)
```

---

## 🔢 3. ANALYTICS ENGINE IMPORTS (Pure Python - No Django)

### analytics/base.py (Lines 1-180)
```python
from abc import ABC, abstractmethod          # Abstract base class
from dataclasses import dataclass, field      # Dataclass definitions
from datetime import date                     # Date handling
from decimal import Decimal                   # Financial calculations
from typing import List, Optional             # Type hints
from enum import Enum                         # Enum for sources/types
```

### analytics/assets.py (Lines 1-205)
```python
from .base import Asset, FinancialAsset, PhysicalAsset
from .base import AssetValuation, Transaction, IncomeRecord
from .base import Dividend, InterestIncome, RentalIncome
from datetime import date
from decimal import Decimal
from typing import Optional, Dict, List
from .analyzers import FinancialAnalyzer
```

### analytics/portfolio.py (Lines 1-63)
```python
from .base import Asset, AssetValuation
from .analyzers import FinancialAnalyzer, RiskAnalyzer
from decimal import Decimal
from typing import Dict, List, Optional
from collections import Counter
```

### analytics/evaluator.py (Lines 1-210)
```python
from dataclasses import dataclass as dataclass_decorator, field
from datetime import date
from decimal import Decimal
from typing import List, Optional, Protocol, Dict
from .base import Asset, Portfolio, AssetValuation
from .analyzers import FinancialAnalyzer, RiskAnalyzer
```

### analytics/analyzers.py (Lines 1-95)
```python
from decimal import Decimal
from datetime import date
from typing import Dict, List, Optional, Protocol
from .base import Asset, AssetValuation
```

---

## 🔄 4. BRIDGE PATTERN CONNECTIONS

### portfolio/bridge.py (Lines 1-250)
```python
from typing import Tuple, List, Dict, Any, Optional
from decimal import Decimal
from django.db.models import Prefetch
from .models import (
    Portfolio, Asset, Stock, Bond, Fund, CashAccount, Gold, RealEstate,
    AssetValuation, Income, HealthAssessment, Alert
)
from analytics.portfolio import Portfolio as AnalyticsPortfolio
from analytics.assets import (
    Stock as AnalyticsStock, Bond as AnalyticsBond, Fund as AnalyticsFund,
    CashAsset, Gold as AnalyticsGold, RealEstate as AnalyticsRealEstate,
    Land as AnalyticsLand
)
from analytics.evaluator import AssetHealthEvaluator, HealthScoreResult
import analytics.analyzers as analyzers_module
```

**Bridge Flow:**
```python
# Django Model → Analytics Object
PortfolioAnalyticsBridge.to_analytics_portfolio(portfolio)
    ├─ queries Django Asset models
    ├─ converts each via _convert_asset()
    ├─ attaches valuations and income records
    └─ returns AnalyticsPortfolio instance
```

---

## 📡 5. MARKET DATA PROVIDER IMPORTS

### portfolio/market_sync.py (Lines 1-650)
```python
from typing import Dict, List, Optional, Tuple, Type
from decimal import Decimal
from datetime import datetime, date, timedelta
from django.utils import timezone
from django.db import transaction
from django.core.exceptions import ObjectDoesNotExist
import logging
import json
import requests  # HTTP requests for market APIs
from decimal import Decimal
from .models import (
    MarketPriceSnapshot, AssetPriceMapping, SyncJobLog, Asset,
    Stock, Bond, Fund, CashAccount, Gold, RealEstate
)
from .market_providers.base import MarketDataProviderBase, PriceQuote
from .market_providers.psx_provider import PSXProvider
```

### portfolio/market_providers/base.py (Lines 1-128)
```python
from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod
import requests
import logging
import re
```

### portfolio/market_providers/psx_provider.py (Lines 1-185)
```python
from .base import MarketDataProviderBase, PriceQuote
from decimal import Decimal
from typing import Optional, Dict, Any
import requests
import logging
import re
from datetime import datetime
from django.conf import settings
```

---

## 🌐 6. WEB VIEWS IMPORTS

### portfolio/views.py (Lines 1-490)
```python
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout as auth_logout
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .models import (
    Portfolio, Asset, Stock, Bond, Fund, CashAccount, Gold, RealEstate,
    AssetValuation, Income, ScoreSetting, FinancialReport
)
from .forms import (
    StockForm, BondForm, FundForm, CashAccountForm, GoldForm, RealEstateForm,
    AssetValuationForm, IncomeForm
)
from .bridge import PortfolioAnalyticsBridge
from datetime import datetime
from decimal import Decimal, InvalidOperation
import json
import shutil
```

### portfolio/api.py (Lines 1-64)
```python
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
import json
from decimal import Decimal
from datetime import datetime
from .bridge import PortfolioAnalyticsBridge
```

---

## ⚙️ 7. FORM IMPORTS

### portfolio/forms.py
```python
from django import forms
from .models import Stock, Bond, Fund, CashAccount, Gold, RealEstate, AssetValuation, Income
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from datetime import date
from decimal import Decimal
```

---

## 📊 8. REPORT GENERATION IMPORTS

### reports/services.py
```python
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.units import inch
from io import BytesIO
from decimal import Decimal
from datetime import datetime
import csv
import json
import os
from pathlib import Path
from .models import FinancialReport
```

---

## 🔐 9. AUTHENTICATION & SECURITY IMPORTS

### config/settings_production.py (Lines 143-221)
```python
# Django Allauth Configuration
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

# Email configuration
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

# Social account settings
SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "SCOPE": ["profile", "email"],
        "AUTH_PARAMS": {"access_type": "online"},
    }
}

# Security headers
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
CSRF_TRUSTED_ORIGINS = ["https://*.vercel.app"]
SESSION_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = False
```

---

## 🧪 10. TESTING IMPORTS

### tests/test_analytics/test_evaluator.py
```python
import pytest
from decimal import Decimal
from datetime import date
from analytics.evaluator import AssetHealthEvaluator, ScoreSettings
from analytics.assets import Stock, Bond, CashAsset
from analytics.base import Portfolio as AnalyticsPortfolio, Asset as AnalyticsAsset
from analytics.base import AssetValuation, Transaction, IncomeRecord
```

---

## 🔗 11. URL ROUTING IMPORTS

### portfolio/urls.py (Lines 1-34)
```python
from django.urls import path
from . import views
from .api import PortfolioHealthAPIView
from .api_history import AssetValuationHistoryAPIView
from .api_sell import AssetSellAPIView
from .api_reports import ReportGenerateAPIView
from .api_market import MarketSyncAPIView
from .api_snapshots import MarketPriceHistoryAPIView, LatestPriceAPIView
```

---

## 🛠️ 12. KEY CONSTANTS & CHOICES

### portfolio/models.py - CHOICES
```python
CURRENCY_CHOICES = [
    ("PKR", "Pakistani Rupee"),
    ("USD", "US Dollar"),
    ("EUR", "Euro"),
]

PROPERTY_TYPE_CHOICES = [
    ("house", "House"),
    ("apartment", "Apartment"),
    ("land", "Land"),
    ("shop", "Shop/Commercial"),
    ("office", "Office"),
]

TRANSACTION_TYPE_CHOICES = [
    ("buy", "Buy"),
    ("sell", "Sell"),
    ("expense", "Expense"),
]

INCOME_TYPE_CHOICES = [
    ("dividend", "Dividend"),
    ("interest", "Interest"),
    ("rental", "Rental Income"),
]

VALUATION_SOURCE_CHOICES = [
    ("manual", "Manual Entry"),
    ("psx", "PSX Price"),
    ("mufap", "MUFAP NAV"),
    ("gold_api", "Gold API"),
    ("forex", "Forex Rate"),
    ("bonds", "Bond Provider"),
]
```

---

## 📈 13. PROVIDER CHAIN CONFIGURATION (market_sync.py:54-64)

```python
PROVIDER_CHAIN = {
    "stock": ["psx"],
    "fund": ["mufap"],
    "gold": ["gold"],
    "cash": ["forex"],
    "bond": ["bonds"],
    "real_estate": ["real_estate"],  # Manual valuation only
}

# Provider mappings
PROVIDERS = {
    "psx": PSXProvider(api_key=settings.PSX_API_KEY if hasattr(settings, 'PSX_API_KEY') else ""),
    "mufap": MUFAPProvider(),
    "gold": GoldProvider(),
    "forex": ForexProvider(),
    "bonds": BondProvider(),
    "real_estate": RealEstateProvider(),
}
```

---

## 🧮 14. SCORING WEIGHTS (evaluator.py:12-37)

```python
DEFAULT_SCORE_SETTINGS = {
    "weight_profitability": Decimal("0.25"),  # 25%
    "weight_diversification": Decimal("0.20"),  # 20%
    "weight_liquidity": Decimal("0.15"),        # 15%
    "weight_risk": Decimal("0.15"),             # 15%
    "weight_growth": Decimal("0.15"),           # 15%
    "weight_income": Decimal("0.10"),           # 10%
}

# Must sum to 1.00
assert sum(DEFAULT_SCORE_SETTINGS.values()) == Decimal("1.00")
```

---

## 🗃️ 15. DATABASE TABLE STRUCTURE SUMMARY

```sql
-- Core Table: assets (multi-table inheritance base)
CREATE TABLE assets (
    id BIGSERIAL PRIMARY KEY,
    portfolio_id INTEGER REFERENCES portfolios(id),
    name VARCHAR(150),
    quantity DECIMAL(15,4),
    cost_basis DECIMAL(15,2),
    purchase_date DATE,
    purchase_price DECIMAL(15,4),
    costs DECIMAL(15,2),
    category VARCHAR(50),
    is_liquid BOOLEAN,
    latest_price DECIMAL(15,4)
);

-- Child Tables (one per asset type)
CREATE TABLE stock (
    asset_ptr_id BIGINT PRIMARY KEY REFERENCES assets(id),
    ticker VARCHAR(10)
);

CREATE TABLE bond (
    asset_ptr_id BIGINT PRIMARY KEY REFERENCES assets(id),
    face_value DECIMAL(15,2),
    price_percent DECIMAL(5,2),
    coupon_rate DECIMAL(5,2)
);

-- History & Audit Tables
CREATE TABLE assetvaluations (
    id BIGSERIAL PRIMARY KEY,
    asset_id BIGINT REFERENCES assets(id),
    valuation_date DATE,
    value DECIMAL(15,2),
    source VARCHAR(20),
    notes TEXT
);

CREATE TABLE marketpricesnapshots (
    id BIGSERIAL PRIMARY KEY,
    asset_id BIGINT REFERENCES assets(id),
    price DECIMAL(15,4),
    change_abs DECIMAL(15,4),
    change_pct DECIMAL(5,2),
    fetched_at TIMESTAMP,
    source VARCHAR(20)
);
```

---

## 📱 16. STATIC FILES STORAGE (settings_production.py)

```python
# WhiteNoise for serverless static files
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
STATICFILES_STORAGE = "whitenoise.storage.StaticFilesStorage"
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = True
STATIC_ROOT = str(BASE_DIR / "staticfiles")
STATIC_URL = "/static/"
STATICFILES_DIRS = [str(BASE_DIR / "static")]
```

---

## ✅ 17. QUICK REFERENCE: Critical Line Numbers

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
| Price Quote DTO | `market_providers/base.py` | 93-128 |
| Score Settings | `analytics/evaluator.py` | 12-37 |

---

## 📋 18. Import Summary Table

| Module | Total Imports | Django Imports | Third-Party |
|--------|---------------|----------------|-------------|
| config/settings_production | ~15 | 0 (uses os.environ) | dj_database_url |
| api/index.py | ~10 | django.* | - |
| portfolio/models.py | ~15 | django.db.models | - |
| analytics/base.py | ~10 | 0 (pure python) | - |
| analytics/assets.py | ~12 | 0 (pure python) | - |
| portfolio/bridge.py | ~25 | django.* | - |
| portfolio/market_sync.py | ~25 | django.* | requests |
| portfolio/views.py | ~30 | django.* | - |
| portfolio/api.py | ~15 | django.* | - |

---

## 🔒 19. Security-Related Imports

```python
# Django security
from django.middleware.security import SecurityMiddleware
from django.middleware.csrf import CsrfViewMiddleware

# Password validation
from django.contrib.auth.password_validation import (
    UserAttributeSimilarityValidator,
    MinimumLengthValidator,
    CommonPasswordValidator,
    NumericPasswordValidator,
)

# SSL/Security headers (settings_production.py)
# SECURE_PROXY_SSL_HEADER
# CSRF_TRUSTED_ORIGINS
# SESSION_COOKIE_SECURE
# CSRF_COOKIE_SECURE
# SECURE_SSL_REDIRECT = False
# SECURE_HSTS_SECONDS = 31536000
# SECURE_HSTS_INCLUDE_SUBDOMAINS = True
# SECURE_HSTS_PRELOAD = True
```

---

*This document catalogs all critical imports, database connections, model definitions, and core logic locations. Use it as a reference for understanding file dependencies and data flow in the AHMS project.*