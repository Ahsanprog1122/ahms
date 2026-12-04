"""Historical valuation API endpoints."""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from portfolio.models import Asset
from decimal import Decimal

class AssetValuationHistoryAPIView(APIView):
    """API endpoint returning historical valuations for a specific asset."""

    permission_classes = [IsAuthenticated]

    def get(self, request, asset_id):
        # Ensure user owns the asset
        try:
            asset = Asset.objects.get(id=asset_id, portfolio__user=request.user)
        except Asset.DoesNotExist:
            return Response({"error": "Asset not found."}, status=404)

        # Get all valuations sorted by date
        valuations = asset.valuations.order_by("valuation_date")

        data = [
            {
                "date": str(v.valuation_date),
                "value": str(v.value),
                "source": v.source,
            }
            for v in valuations
        ]

        return Response({
            "asset_id": asset.id,
            "asset_name": asset.name,
            "history": data
        })
