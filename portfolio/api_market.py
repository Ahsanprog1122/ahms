"""API endpoint for triggering live market price synchronization."""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from portfolio.models import Portfolio
from portfolio.market_sync import PakistaniMarketDataFetcher


class MarketSyncAPIView(APIView):
    """POST /portfolio/api/market/sync/

    Triggers live market data synchronization for the authenticated user's portfolio.
    Fetches latest PSX stock quotes, gold rates, and currency benchmarks,
    updating asset valuations and recording historical price snapshots.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        portfolio = Portfolio.objects.filter(user=request.user).first()
        if not portfolio:
            return Response({"error": "No portfolio found."}, status=status.HTTP_404_NOT_FOUND)

        sync_result = PakistaniMarketDataFetcher.sync_portfolio_market_prices(portfolio)

        return Response({
            "message": "Market price synchronization completed.",
            "portfolio_name": portfolio.name,
            "synced_assets_count": sync_result["synced_assets"],
            "errors": sync_result["errors"],
            "timestamp": sync_result["timestamp"],
        }, status=status.HTTP_200_OK)
