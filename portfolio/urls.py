"""portfolio URL routing for all proposal screens."""

from django.urls import path
from . import views
from .api import PortfolioHealthAPIView
from .api_history import AssetValuationHistoryAPIView
from .api_sell import AssetSellAPIView
from .api_reports import ReportGenerateAPIView
from .api_market import MarketSyncAPIView
from .api_snapshots import MarketPriceHistoryAPIView, LatestPriceAPIView

urlpatterns = [
    # Core proposal screens
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("assets/", views.asset_list_view, name="asset_list"),
    path("assets/add/<str:asset_type>/", views.asset_create_view, name="asset_create"),
    path("assets/<int:asset_id>/", views.asset_detail_view, name="asset_detail"),
    path("analysis/", views.portfolio_analysis_view, name="portfolio_analysis"),
    path("health-score/", views.health_score_detail_view, name="health_score_detail"),
    path("alerts/", views.alerts_list_view, name="alerts_list"),
    path("reports/", views.reports_view, name="reports_view"),
    path("reports/<int:report_id>/download/", views.report_download_view, name="report_download"),
    path("reports/<int:report_id>/delete/", views.report_delete_view, name="report_delete"),
    path("settings/", views.settings_view, name="settings_view"),
    path("settings/export/", views.settings_export_view, name="settings_export"),
    # API endpoints
    path("api/health/", PortfolioHealthAPIView.as_view(), name="api_portfolio_health"),
    path("api/assets/<int:asset_id>/history/", AssetValuationHistoryAPIView.as_view(), name="api_asset_history"),
    path("api/assets/<int:asset_id>/prices/", MarketPriceHistoryAPIView.as_view(), name="api_asset_prices"),
    path("api/assets/<int:asset_id>/sell/", AssetSellAPIView.as_view(), name="api_asset_sell"),
    path("api/reports/generate/", ReportGenerateAPIView.as_view(), name="api_report_generate"),
    path("api/market/sync/", MarketSyncAPIView.as_view(), name="api_market_sync"),
    path("api/market/latest/", LatestPriceAPIView.as_view(), name="api_market_latest"),
]
