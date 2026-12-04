# AHMS Complete Database Schema for PostgreSQL

## Authentication Tables (django.contrib.auth + allauth)

### Core User Tables
| Table | Fields | Description |
|-------|--------|-------------|
| `auth_user` | id, password, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined | User accounts |
| `auth_group` | id, name | User groups |
| `auth_user_groups` | id, user_id, group_id | User-group relationships |
| `auth_permission` | id, name, content_type_id, codename | Permissions |
| `auth_user_user_permissions` | id, user_id, permission_id | User-permission relationships |
| `django_content_type` | id, app_label, model | Content types |
| `django_session` | session_key, session_data, expire_date | User sessions |
| `django_migrations` | id, app, name, applied | Migration history |

### Allauth Tables (Google OAuth)
| Table | Fields | Description |
|-------|--------|-------------|
| `socialaccount_socialaccount` | id, user_id, provider, uid, last_login, date_joined, extra_data | Social account linked to user |
| `socialaccount_socialtoken` | id, socialaccount_id, token, token_secret, expires_at | OAuth access token |
| `socialaccount_app` | id, provider, name, client_id, secret | OAuth app configuration |
| `socialaccount_socialaccount_groups` | id, socialaccount_id, group_id | Social account-group relationships |
| `socialaccount_socialaccount_users` | id, socialaccount_id, user_id | Many-to-many user relationships |
| `account_emailaddress` | id, user_id, email, email_primary, verified, created | User email addresses |
| `account_emailconfirmation` | id, email_address_id, key, created, sent, confirmed | Email verification |
| `sites_site` | id, domain, name | Site configuration for allauth |

## Portfolio Models (portfolios database)

### Core Tables
| Table | Fields Key | Description |
|-------|--------------|-------------|
| `portfolio_portfolio` | id, user_id, name, base_currency, is_default, created_at | User portfolios |
| `portfolio_asset` | id, portfolio_id, name, category, is_liquid, purchase_price, purchase_date, quantity, costs | Base asset table (parent) |
| `portfolio_stock` | id, ticker, exchange, latest_price | Stock holdings |
| `portfolio_bond` | id, face_value, price_percent, coupon_rate, maturity_date | Bond holdings |
| `portfolio_fund` | id, fund_code, latest_nav | Mutual fund holdings |
| `portfolio_cashaccount` | id, bank_name, interest_rate | Cash/bank accounts |
| `portfolio_gold` | id, unit_type, purity, latest_unit_price | Gold holdings |
| `portfolio_realestate` | id, property_type, area_size, area_unit, location | Real estate holdings |

### Transaction & Tracking Tables
| Table | Fields Key | Description |
|-------|--------------|-------------|
| `portfolio_assetvaluation` | id, asset_id, valuation_date, value, source | Historical valuations (append-only) |
| `portfolio_transaction` | id, asset_id, transaction_type, quantity, price_per_unit, fees | Buy/sell/expense records |
| `portfolio_income` | id, asset_id, income_type, amount, received_date | Dividends, interest, rent |

### Health & Analytics Tables
| Table | Fields Key | Description |
|-------|--------------|-------------|
| `portfolio_healthassessment` | id, portfolio_id, total_score, band, profitability_score, diversification_score, liquidity_score, risk_score, growth_score, income_score | Health score snapshots |
| `portfolio_scoresetting` | id, portfolio_id, weight_* fields | Health score weights |
| `portfolio_financialreport` | id, portfolio_id, report_type, title, generated_at, file_path | Archived reports |

## Market Data Synchronization

### Provider Configuration
| Table | Fields Key | Description |
|-------|--------------|-------------|
| `portfolio_marketdataprovider` | id, name, provider_type, base_url, api_key_env_var, is_active, update_frequency_hours, priority, rate_limit_per_minute | Market data providers |

### Asset Price Mapping
| Table | Fields Key | Description |
|-------|--------------|-------------|
| `portfolio_assetpricemapping` | id, asset_id, psx_ticker, mufap_fund_code, gold_unit_type, forex_pair, bond_isin, auto_sync_enabled, last_synced_at | Maps assets to provider identifiers |
| `portfolio_assetpricemapping_fallback_providers` | id, assetpricemapping_id, marketdataprovider_id | Many-to-many fallback providers |

### Price History (Append-Only)
| Table | Fields Key | Description |
|-------|--------------|-------------|
| `portfolio_marketpricesnapshot` | id, provider_id, asset_mapping_id, asset_id, price, price_currency, price_unit, change_percent, volume, market_cap, snapshot_date, snapshot_time, source, is_verified, raw_response | Price snapshots (never overwritten) |

**Indexes**: (asset_mapping, snapshot_date), (provider, snapshot_date), (asset, created_at)

### Daily Portfolio Tracking
| Table | Fields Key | Description |
|-------|--------------|-------------|
| `portfolio_dailyportfoliovaluation` | id, portfolio_id, valuation_date, total_market_value, total_cost_basis, total_unrealized_pl, daily_pl, previous_valuation_id | Daily portfolio P&L |
| `portfolio_dailyassetvaluation` | id, daily_portfolio_valuation_id, asset_id, current_price, current_value, cost_basis, unrealized_pl, daily_pl, is_stale | Daily asset P&L |

**Unique Constraint**: (portfolio, valuation_date)

### Alerts & Job Logging
| Table | Fields Key | Description |
|-------|--------------|-------------|
| `portfolio_pricealert` | id, portfolio_id, asset_id, alert_type, severity, threshold_percent, triggered_value, message | Price change alerts |
| `portfolio_syncjoblog` | id, portfolio_id, provider_id, parent_job_id, job_type, status, total_assets, assets_succeeded, assets_failed, started_at, completed_at, duration_seconds | Sync job audit trail |

**Indexes**: (portfolio, started_at), (provider, started_at)

---

## Database Migration Sequence

```bash
# 1. Apply migrations
python manage.py migrate

# 2. Create superuser
python manage.py createsuperuser

# 3. Create default site (if not done)
python manage.py shell -c "from django.contrib.sites.models import Site; Site.objects.update_or_create(id=1, defaults={'name': 'AHMS', 'domain': 'localhost:8000'})"
```

## Connection Pooling (Recommended for Production)

Neon supports connection pooling. Add to `config/settings.local.json`:

```json
{
  "DATABASES": {
    "default": {
      "ENGINE": "django.db.backends.postgresql",
      "OPTIONS": {
        "sslmode": "require",
        "pool_size": 20
      }
    }
  }
}
```

## PostgreSQL Extensions (Optional)

For Neon.tech, you may want to enable:
- `uuid-ossp` - for UUID generation
- `pgcrypto` - for encryption

```sql
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
```

## Data Size Estimates

| Table | Records | Estimated Size |
|-------|---------|----------------|
| auth_user | ~10 | 1 KB |
| portfolio_portfolio | ~10 | 1 KB |
| portfolio_asset | ~50 | 5 KB |
| portfolio_stock/bond/fund/etc | ~50 | 5 KB |
| portfolio_assetvaluation | ~500 | 50 KB |
| portfolio_transaction | ~500 | 50 KB |
| portfolio_marketpricesnapshot | ~1000+ | 200 KB |
| portfolio_syncjoblog | ~1000+ | 150 KB |
| portfolio_dailyassetvaluation | ~1000+ | 150 KB |

**Total Database Size**: < 5 MB (for typical portfolio)

## Testing the Setup

After deployment, verify:

```bash
# 1. Check Django can connect
python manage.py dbshell -c "SELECT version();"

# 2. Run migration check
python manage.py check --deploy

# 3. Test server
python manage.py runserver
```

Expected output:
```
PostgreSQL: PostgreSQL 14.x on x86_64-pc-linux-gnu
Django Version: 6.1.3
Database: postgresql://neon_user:***@host.neon.tech:5432/ahms
```

---

## Ready for Neon Deployment ✓

All models are defined in migrations 0001-0005. The schema supports:
- ✅ Multi-table inheritance for 7 asset types
- ✅ Append-only price history
- ✅ Hierarchical job logging
- ✅ Health scoring with configurable weights
- ✅ All market data sync requirements
- ✅ Google OAuth authentication with allauth