"""API endpoints for historical market price snapshots."""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from portfolio.models import Asset, MarketPriceSnapshot, Portfolio
from decimal import Decimal
from datetime import timedelta, datetime
from django.utils import timezone


class MarketPriceHistoryAPIView(APIView):
    """GET /portfolio/api/assets/<id>/prices/

    Returns historical market price snapshots for a specific asset,
    including live price updates from PSX/MUFAP/gold/forex providers.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, asset_id):
        # Ensure user owns the asset
        try:
            asset = Asset.objects.get(
                id=asset_id,
                portfolio__user=request.user
            )
        except Asset.DoesNotExist:
            return Response({"error": "Asset not found."}, status=404)

        # Get price history - use created_at as fallback for fetched_at
        days = int(request.query_params.get('days', 30))
        cutoff = timezone.now() - timedelta(days=days)

        snapshots = MarketPriceSnapshot.objects.filter(
            asset_mapping__asset=asset,
            created_at__gte=cutoff
        ).select_related('provider').order_by('-created_at')

        data = [
            {
                "date": str(s.snapshot_date),
                "time": str(s.snapshot_time),
                "price": str(s.price),
                "currency": s.price_currency,
                "unit": s.price_unit,
                "source": s.source,
                "provider": s.provider.name if s.provider else "unknown",
                "change_percent": str(s.change_percent) if s.change_percent else None,
                "is_verified": s.is_verified,
                "raw_data": s.raw_response if s.raw_response else {},
                "fetched_at": str(s.created_at),
            }
            for s in snapshots
        ]

        # Get latest price if available
        latest = snapshots.first()
        current = {
            "price": str(latest.price) if latest else None,
            "currency": latest.price_currency if latest else "PKR",
            "unit": latest.price_unit if latest else "",
            "source": latest.source if latest else "manual",
            "provider": latest.provider.name if latest and latest.provider else "Stale",
            "is_stale": not latest.is_verified if latest else True,
            "fetched_at": str(latest.created_at) if latest else None,
        } if latest else {"is_stale": True}

        return Response({
            "asset_id": asset.id,
            "asset_name": asset.name,
            "current_price": current,
            "price_history": data,
            "total_snapshots": snapshots.count(),
        })


class LatestPriceAPIView(APIView):
    """GET /portfolio/api/market/latest/

    Returns latest market prices for all assets in the user's portfolio,
    with stale price indicators and provider information.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        from portfolio.market_sync import MarketDataService

        portfolio = Portfolio.objects.filter(user=request.user).first()
        if not portfolio:
            return Response({"error": "No portfolio found."}, status=404)

        service = MarketDataService()

        # Get latest price for each asset
        results = []
        for asset in portfolio.assets.all():
            latest = MarketPriceSnapshot.objects.filter(
                asset_mapping__asset=asset
            ).order_by('-created_at').first()

            if latest:
                results.append({
                    "asset_id": asset.id,
                    "asset_name": asset.name,
                    "category": asset.category,
                    "price": str(latest.price),
                    "currency": latest.price_currency,
                    "unit": latest.price_unit,
                    "source": latest.source,
                    "provider": latest.provider.name if latest.provider else "unknown",
                    "provider_type": latest.provider.provider_type if latest.provider else None,
                    "is_verified": latest.is_verified,
                    "is_stale": not latest.is_verified,
                    "fetched_at": str(latest.created_at),
                    "change_percent": str(latest.change_percent) if latest.change_percent else None,
                })

        return Response({
            "portfolio_name": portfolio.name,
            "assets_count": len(results),
            "assets": results,
        })