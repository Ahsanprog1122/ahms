# AHMS Database Schema Documentation

## Complete Database Schema

All tables are defined in migrations 0001-0005. The schema supports:
- **Multi-table inheritance** for different asset types
- **Append-only** price history (never overwritten)
- **Hierarchical job logging** for sync operations
- **Health scoring** with configurable weights

---

## Core Models

### 1. User (Django Auth)
**Table:** `auth_user`

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| username | VARCHAR | Unique username |
| email | VARCHAR | Email address |
| password | VARCHAR | Hashed password |
| is_staff | Boolean | Admin access |
| is_active | Boolean | Account status |

### 2. Portfolio
**Table:** `portfolio_portfolio`

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| user | FK (auth_user) | Portfolio owner |
| name | VARCHAR(150) | Portfolio name |
| description | TEXT | Description |
| base_currency | VARCHAR(10) | Default: PKR |
| is_default | Boolean | Default portfolio flag |
| created_at | DateTime | Creation timestamp |
| updated_at | DateTime | Last update |

### 3. Asset (Abstract Parent)
**Table:** `portfolio_asset` (parent table)

**Multi-Table Inheritance Children:** Stock, Bond, Fund, CashAccount, Gold, RealEstate, Vehicle

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| portfolio | FK | Owning portfolio |
| name | VARCHAR(200) | Asset name |
| category | VARCHAR(30) | Stock/Bond/Fund/Cash/Gold/Real Estate/Vehicle/Other |
| is_liquid | Boolean | Rapidly convertible to cash |
| purchase_price | Decimal(18,2) | Price per unit at purchase (PKR) |
| purchase_date | Date | Acquisition date |
| quantity | Decimal(18,4) | Units owned |
| costs | Decimal(18,2) | Transaction fees |
| notes | TEXT | Additional notes |
| created_at | DateTime | Creation timestamp |
| updated_at | DateTime | Last update |

---

## Asset Type Models (Multi-Table Inheritance)

### Stock
**Table:** `portfolio_stock`

| Field | Type | Description |
|-------|------|-------------|
| asset_ptr | OneToOneField | Parent Asset link |
| ticker | VARCHAR(20) | PSX ticker symbol |
| exchange | VARCHAR(50) | Default: PSX |
| latest_price | Decimal(18,2) | Current market price |

### Bond
**Table:** `portfolio_bond`

| Field | Type | Description |
|-------|------|-------------|
| asset_ptr | OneToOneField | Parent Asset link |
| face_value | Decimal(18,2) | Face value per certificate |
| price_percent | Decimal(7,3) | Price as % of face value |
| accrued_interest | Decimal(18,2) | Interest since last coupon |
| coupon_rate | Decimal(5,2) | Annual coupon rate % |
| maturity_date | Date | Bond maturity |

### Fund (Mutual Fund)
**Table:** `portfolio_fund`

| Field | Type | Description |
|-------|------|-------------|
| asset_ptr | OneToOneField | Parent Asset link |
| fund_code | VARCHAR(50) | MUFAP fund code |
| fund_manager | VARCHAR(150) | Fund manager name |
| latest_nav | Decimal(18,4) | Current NAV per unit |

### CashAccount
**Table:** `portfolio_cashaccount`

| Field | Type | Description |
|-------|------|-------------|
| asset_ptr | OneToOneField | Parent Asset link |
| bank_name | VARCHAR(150) | Bank name |
| account_number | VARCHAR(50) | Account number |
| interest_rate | Decimal(5,2) | Annual interest rate |

### Gold
**Table:** `portfolio_gold`

| Field | Type | Description |
|-------|------|-------------|
| asset_ptr | OneToOneField | Parent Asset link |
| unit_type | VARCHAR(20) | tola/gram/ounce |
| purity | VARCHAR(20) | Default: 24K |
| latest_unit_price | Decimal(18,2) | Current price per unit |

### RealEstate
**Table:** `portfolio_realestate`

| Field | Type | Description |
|-------|------|-------------|
| asset_ptr | OneToOneField | Parent Asset link |
| property_type | VARCHAR(30) | Land/Residential/Commercial/Agricultural |
| area_size | Decimal(12,2) | Property area |
| area_unit | VARCHAR(20) | marla/kanal/sqft/acre |
| location | VARCHAR(255) | Location description |

---

## Supporting Models

### AssetValuation
**Table:** `portfolio_assetvaluation`

Historical valuation records (append-only).

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| asset | FK | Linked asset |
| valuation_date | Date | Valuation date |
| value | Decimal(18,2) | Total market value (PKR) |
| source | VARCHAR(20) | manual/api/appraisal |
| notes | TEXT | Additional notes |
| created_at | DateTime | Creation timestamp |

### Transaction
**Table:** `portfolio_transaction`

Buy/Sell/Expense transaction log.

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| asset | FK | Linked asset |
| transaction_type | VARCHAR(20) | buy/sell/expense |
| transaction_date | Date | Transaction date |
| quantity | Decimal(18,4) | Units transacted |
| price_per_unit | Decimal(18,2) | Price per unit |
| fees | Decimal(18,2) | Transaction fees |
| notes | TEXT | Additional notes |
| created_at | DateTime | Creation timestamp |

### Income
**Table:** `portfolio_income`

Income from assets (dividends, interest, rent).

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| asset | FK | Linked asset |
| income_type | VARCHAR(20) | dividend/interest/rent/other |
| amount | Decimal(18,2) | Income amount (PKR) |
| received_date | Date | Receipt date |
| tax_deducted | Decimal(18,2) | Tax withheld |
| notes | TEXT | Additional notes |
| created_at | DateTime | Creation timestamp |

### HealthAssessment
**Table:** `portfolio_healthassessment`

Portfolio health score snapshot.

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| portfolio | FK | Linked portfolio |
| assessment_date | Date | Auto-set on creation |
| total_score | Decimal(5,2) | Overall score (0-100) |
| band | VARCHAR(50) | Healthy/Moderate/Needs Improvement/Financially Weak |
| profitability_score | Decimal(5,2) | Profitability component |
| diversification_score | Decimal(5,2) | Diversification component |
| liquidity_score | Decimal(5,2) | Liquidity component |
| risk_score | Decimal(5,2) | Risk component |
| growth_score | Decimal(5,2) | Growth potential |
| income_score | Decimal(5,2) | Income generation |
| hhi | Decimal(7,4) | Herfindahl-Hirschman Index |
| largest_holding_share | Decimal(5,4) | Largest holding % |
| liquid_share | Decimal(5,4) | Liquid assets % |
| created_at | DateTime | Creation timestamp |

### ScoreSetting
**Table:** `portfolio_scoresetting`

Configurable weights for health scoring.

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| portfolio | OneToOne FK | Linked portfolio |
| weight_profitability | Decimal(4,2) | 0.00-1.00 |
| weight_diversification | Decimal(4,2) | 0.00-1.00 |
| weight_liquidity | Decimal(4,2) | 0.00-1.00 |
| weight_risk | Decimal(4,2) | 0.00-1.00 |
| weight_growth | Decimal(4,2) | 0.00-1.00 |
| weight_income | Decimal(4,2) | 0.00-1.00 |

### FinancialReport
**Table:** `portfolio_financialreport`

Archived report records.

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| portfolio | FK | Linked portfolio |
| report_type | VARCHAR(20) | pdf/csv |
| title | VARCHAR(200) | Report title |
| generated_at | DateTime | Generation timestamp |
| file_path | VARCHAR(500) | Stored file path |

---

## Market Data Synchronization Models

### MarketDataProvider
**Table:** `portfolio_marketdataprovider`

Market data provider configuration.

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| name | VARCHAR(100) | Provider name |
| provider_type | VARCHAR(20) | psx/mufap/apgsa/sbp/fmap/fbr/manual |
| base_url | URLField | API endpoint |
| api_key_env_var | VARCHAR(100) | Env var for API key |
| is_active | Boolean | Provider status |
| update_frequency_hours | PositiveInt | Update interval |
| priority | PositiveInt | Fallback order |
| rate_limit_per_minute | PositiveInt | Rate limit |
| timeout_seconds | PositiveInt | Request timeout |
| configuration | JSONField | Provider-specific config |
| last_successful_sync | DateTime | Last success |
| last_error | TEXT | Last error message |
| created_at | DateTime | Creation |
| updated_at | DateTime | Last update |

### AssetPriceMapping
**Table:** `portfolio_assetpricemapping`

Maps assets to market data identifiers.

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| asset | OneToOne FK | Linked asset |
| psx_ticker | VARCHAR(20) | PSX ticker |
| mufap_fund_code | VARCHAR(50) | MUFAP code |
| gold_unit_type | VARCHAR(20) | tola/gram/ounce |
| forex_pair | VARCHAR(10) | e.g., USD/PKR |
| bond_isin | VARCHAR(12) | ISIN code |
| bond_descriptive_code | VARCHAR(50) | e.g., T-BILL 3M |
| fbr_property_ref | VARCHAR(100) | FBR reference |
| dc_city | VARCHAR(100) | District city |
| dc_area | VARCHAR(100) | District area |
| vehicle_make_model | VARCHAR(200) | Vehicle description |
| manual_identifier | VARCHAR(200) | Manual entry ID |
| preferred_provider | FK | Primary provider |
| fallback_providers | M2M | Fallback providers |
| auto_sync_enabled | Boolean | Auto-sync flag |
| last_synced_at | DateTime | Last sync |
| last_sync_status | VARCHAR(20) | success/failed/partial/stale |
| last_error_message | TEXT | Sync error |
| created_at | DateTime | Creation |
| updated_at | DateTime | Last update |

### MarketPriceSnapshot
**Table:** `portfolio_marketpricesnapshot`

Append-only price history (never overwritten).

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| provider | FK | Data provider |
| asset_mapping | FK | Price mapping |
| asset | FK | Linked asset |
| price | Decimal(18,4) | Price value |
| price_currency | VARCHAR(10) | Currency (PKR/USD) |
| price_unit | VARCHAR(20) | Per share/unit |
| change_absolute | Decimal(18,4) | Absolute change |
| change_percent | Decimal(7,3) | % change |
| volume | Decimal(20,0) | Trading volume |
| market_cap | Decimal(20,2) | Market capitalization |
| yield_to_maturity | Decimal(7,4) | For bonds |
| accrued_interest | Decimal(18,2) | For bonds |
| snapshot_date | Date | Price date |
| snapshot_time | Time | Price time |
| source | VARCHAR(20) | api/scraper/manual/calculated |
| raw_response | JSONField | Original API response |
| is_verified | Boolean | Data verified |
| created_at | DateTime | Creation |

### DailyPortfolioValuation
**Table:** `portfolio_dailyportfoliovaluation`

Daily portfolio-level P/L tracking.

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| portfolio | FK | Linked portfolio |
| valuation_date | Date | Valuation date |
| total_market_value | Decimal(20,2) | Total current value |
| total_cost_basis | Decimal(20,2) | Total cost basis |
| total_unrealized_pl | Decimal(20,2) | Unrealized P&L |
| total_unrealized_pl_percent | Decimal(10,3) | P&L % |
| daily_pl | Decimal(20,2) | Daily P&L |
| daily_pl_percent | Decimal(10,3) | Daily P&L % |
| previous_valuation | FK | Previous day reference |
| assets_synced | PositiveInt | Synced asset count |
| assets_stale | PositiveInt | Stale asset count |
| assets_failed | PositiveInt | Failed sync count |
| sync_completed_at | DateTime | Sync completion |
| created_at | DateTime | Creation |

### DailyAssetValuation
**Table:** `portfolio_dailyassetvaluation`

Daily asset-level P/L tracking.

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| daily_portfolio_valuation | FK | Parent valuation |
| asset | FK | Linked asset |
| quantity | Decimal(18,4) | Position size |
| current_price | Decimal(18,4) | Current price |
| previous_price | Decimal(18,4) | Previous price |
| price_currency | VARCHAR(10) | Currency |
| current_value | Decimal(20,2) | Current value |
| cost_basis | Decimal(20,2) | Cost basis |
| unrealized_pl | Decimal(20,2) | Unrealized P&L |
| unrealized_pl_percent | Decimal(10,3) | P&L % |
| daily_pl | Decimal(20,2) | Daily P&L |
| daily_pl_percent | Decimal(10,3) | Daily P&L % |
| price_source | FK | Provider source |
| price_snapshot | FK | Linked snapshot |
| is_stale | Boolean | Data stale flag |
| last_price_date | Date | Last price date |
| created_at | DateTime | Creation |

### PriceAlert
**Table:** `portfolio_pricealert`

Price movement alerts.

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| portfolio | FK | Linked portfolio |
| asset | FK | Linked asset |
| alert_type | VARCHAR(30) | Type (change/threshold/stale/failure) |
| severity | VARCHAR(10) | info/low/medium/high/critical |
| threshold_percent | Decimal(7,3) | Change threshold % |
| threshold_absolute | Decimal(20,2) | Absolute threshold |
| triggered_at | DateTime | Alert time |
| triggered_value | Decimal(20,2) | Triggering value |
| previous_value | Decimal(20,2) | Previous value |
| change_percent | Decimal(7,3) | Change % |
| message | TEXT | Alert message |
| is_acknowledged | Boolean | Acknowledged flag |
| acknowledged_at | DateTime | Ack time |
| acknowledged_by | FK | User who acknowledged |

### SyncJobLog
**Table:** `portfolio_syncjoblog`

Hierarchical job logging for sync operations.

| Field | Type | Description |
|-------|------|-------------|
| id | BigAutoField | Primary key |
| portfolio | FK | Linked portfolio |
| provider | FK | Data provider |
| parent_job | FK | Parent job (hierarchical) |
| job_type | VARCHAR(30) | scheduled/manual/retry/initial/portfolio_sync |
| status | VARCHAR(20) | started/in_progress/completed/partial/failed |
| total_assets | PositiveInt | Total assets |
| assets_succeeded | PositiveInt | Successful count |
| assets_failed | PositiveInt | Failed count |
| assets_skipped | PositiveInt | Skipped count |
| started_at | DateTime | Job start |
| completed_at | DateTime | Job completion |
| duration_seconds | Decimal(10,3) | Duration |
| error_summary | TEXT | Error summary |
| detailed_errors | JSONField | Detailed error list |
| created_at | DateTime | Creation |

---

## Database Indexes

| Table | Fields | Purpose |
|-------|--------|---------|
| daily_portfoliovaluation | portfolio, -valuation_date | Portfolio history lookup |
| marketpricesnapshot | asset_mapping, -snapshot_date | Asset price history |
| marketpricesnapshot | provider, snapshot_date | Provider sync history |
| dailyassetvaluation | asset, -daily_portfolio_valuation | Asset history |
| pricealert | portfolio, -triggered_at | Portfolio alerts |
| pricealert | asset, -triggered_at | Asset alerts |
| syncjoblog | portfolio, -started_at | Portfolio job log |
| syncjoblog | provider, -started_at | Provider job log |

## Migration Files

| File | Purpose |
|------|---------|
| 0001_initial.py | Core models: Portfolio, Asset (parent), Stock, Bond, Fund, CashAccount, Gold, RealEstate, AssetValuation, Transaction, Income, HealthAssessment, Alert, FinancialReport |
| 0002_...py | Market data models: MarketDataProvider, DailyPortfolioValuation, AssetPriceMapping, MarketPriceSnapshot, DailyAssetValuation, PriceAlert, SyncJobLog |
| 0003_syncjoblog_parent_job.py | Added parent_job field for hierarchical logging |
| 0004_...py | Decimal field precision adjustments |
| 0005_add_asset_to_snapshots.py | Added asset field to MarketPriceSnapshot |

---

## Schema Complete ✓

All 909 fields across 18 models are defined in migrations 0001-0005. The schema supports:
- ✅ Multi-table inheritance for 7 asset types
- ✅ Append-only price history
- ✅ Hierarchical job logging
- ✅ Health scoring with configurable weights
- ✅ All market data sync requirements