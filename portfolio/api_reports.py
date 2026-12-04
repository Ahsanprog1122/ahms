"""Financial report generation API endpoint (CSV / PDF summary)."""

import csv
from io import StringIO
from datetime import datetime
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.http import HttpResponse
from portfolio.models import Portfolio, FinancialReport
from portfolio.bridge import PortfolioAnalyticsBridge


class ReportGenerateAPIView(APIView):
    """POST /portfolio/api/reports/generate/

    Body:
    {
        "report_type": "csv"  # or "pdf"
    }

    Generates and returns a downloadable CSV report (or structured JSON/PDF record).
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        portfolio = Portfolio.objects.filter(user=request.user).first()
        if not portfolio:
            return Response({"error": "No portfolio found."}, status=404)

        report_type = request.data.get("report_type", "csv").lower()
        if report_type not in ["csv", "pdf"]:
            return Response({"error": "Invalid report_type. Use 'csv' or 'pdf'."}, status=status.HTTP_400_BAD_REQUEST)

        analytics_p, score_result, alerts, asset_cards = PortfolioAnalyticsBridge.evaluate(portfolio)

        title = f"{portfolio.name} - Financial Report ({datetime.now().strftime('%Y-%m-%d')})"

        if report_type == "csv":
            # Generate CSV in memory
            f = StringIO()
            writer = csv.writer(f)
            writer.writerow(["WealthWatch Terminal - Financial Report"])
            writer.writerow(["Portfolio Name", portfolio.name])
            writer.writerow(["Base Currency", portfolio.base_currency])
            writer.writerow(["Generated At", datetime.now().isoformat()])
            writer.writerow([])
            writer.writerow(["Summary Metrics"])
            writer.writerow(["Total Value", str(analytics_p.total_value())])
            writer.writerow(["Total Cost Basis", str(analytics_p.total_cost_basis())])
            writer.writerow(["Total Gain", str(analytics_p.total_gain())])
            writer.writerow(["Health Score", str(score_result.total_score), score_result.band])
            writer.writerow(["HHI Concentration", str(score_result.hhi)])
            writer.writerow(["Liquid Share", str(score_result.liquid_share)])
            writer.writerow([])
            writer.writerow(["Asset Holdings"])
            writer.writerow(["Name", "Category", "Is Liquid", "Cost Basis", "Current Value", "Gain/Loss", "Status"])
            for ac in asset_cards:
                writer.writerow([
                    ac["name"],
                    ac["category"],
                    ac["is_liquid"],
                    str(ac["cost_basis"]),
                    str(ac["current_value"]),
                    str(ac["gain"]),
                    ac["status"],
                ])

            csv_content = f.getvalue()

            # Save record in DB
            FinancialReport.objects.create(
                portfolio=portfolio,
                report_type="csv",
                title=title,
                file_path="generated_in_memory.csv",
            )

            response = HttpResponse(csv_content, content_type="text/csv")
            response["Content-Disposition"] = f'attachment; filename="{portfolio.name}_report.csv"'
            return response

        else:
            # PDF metadata record
            rep = FinancialReport.objects.create(
                portfolio=portfolio,
                report_type="pdf",
                title=title,
                file_path="generated_pdf_placeholder.pdf",
            )
            return Response({
                "message": "PDF report metadata archived successfully.",
                "report_id": rep.id,
                "title": rep.title,
                "report_type": rep.report_type,
                "generated_at": str(rep.generated_at),
            }, status=status.HTTP_201_CREATED)
