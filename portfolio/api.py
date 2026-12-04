"""REST API views and serializers for AHMS portfolio analytics."""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from portfolio.models import Portfolio
from portfolio.bridge import PortfolioAnalyticsBridge


class PortfolioHealthAPIView(APIView):
    """API endpoint returning portfolio health score, metrics, and alerts as JSON."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        portfolio = Portfolio.objects.filter(user=request.user).first()
        if not portfolio:
            return Response({"error": "No portfolio found for user."}, status=404)

        analytics_p, score_result, alerts, asset_cards = PortfolioAnalyticsBridge.evaluate(portfolio)

        return Response({
            "portfolio_name": portfolio.name,
            "base_currency": portfolio.base_currency,
            "total_value": str(analytics_p.total_value()),
            "cost_basis": str(analytics_p.total_cost_basis()),
            "total_gain": str(analytics_p.total_gain()),
            "liquid_value": str(analytics_p.liquid_value()),
            "liquid_share": str(score_result.liquid_share),
            "hhi": str(score_result.hhi),
            "largest_holding_share": str(score_result.largest_holding_share),
            "health_score": {
                "total_score": str(score_result.total_score),
                "band": score_result.band,
                "profitability": str(score_result.profitability_score),
                "diversification": str(score_result.diversification_score),
                "liquidity": str(score_result.liquidity_score),
                "risk": str(score_result.risk_score),
                "growth": str(score_result.growth_score),
                "income": str(score_result.income_score),
            },
            "alerts": [
                {
                    "severity": alert.severity,
                    "title": alert.title,
                    "message": alert.message,
                    "recommendation": alert.recommendation,
                }
                for alert in alerts
            ],
            "assets": [
                {
                    "name": ac["name"],
                    "category": ac["category"],
                    "is_liquid": ac["is_liquid"],
                    "cost_basis": str(ac["cost_basis"]),
                    "current_value": str(ac["current_value"]),
                    "gain": str(ac["gain"]),
                    "status": ac["status"],
                }
                for ac in asset_cards
            ],
        })
