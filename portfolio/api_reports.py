"""Financial report generation API endpoint (PDF / CSV)."""

from django.http import HttpResponse
from django.urls import reverse
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from portfolio.models import Portfolio
from reports.services import generate_and_archive_report


class ReportGenerateAPIView(APIView):
    """POST /portfolio/api/reports/generate/

    Body:
    {
        "report_type": "pdf" | "csv",
        "period": "ytd" | "12m" | "all",
        "mode": "download" | "archive"  (optional, defaults to "download")
    }
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        portfolio = Portfolio.objects.filter(user=request.user).first()
        if not portfolio:
            return Response({"error": "No portfolio found."}, status=status.HTTP_404_NOT_FOUND)

        report_type = str(request.data.get("report_type", "csv")).lower()
        if report_type not in ("csv", "pdf"):
            return Response(
                {"error": "Invalid report_type. Use 'csv' or 'pdf'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        period = str(request.data.get("period", "all")).lower()
        mode = str(request.data.get("mode", "download")).lower()

        report, payload, content_type, filename = generate_and_archive_report(
            portfolio=portfolio,
            report_type=report_type,
            period=period,
        )

        if mode == "archive":
            return Response(
                {
                    "message": "Report generated and archived successfully.",
                    "report_id": report.id,
                    "title": report.title,
                    "report_type": report.report_type,
                    "generated_at": report.generated_at.isoformat(),
                    "download_url": reverse("report_download", args=[report.id]),
                },
                status=status.HTTP_201_CREATED,
            )

        response = HttpResponse(payload, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        response["X-Report-Id"] = str(report.id)
        response["X-Report-Title"] = report.title
        return response
