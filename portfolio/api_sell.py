"""Sell-asset API endpoint using FIFO realized-gain engine."""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.shortcuts import get_object_or_404
from decimal import Decimal
from portfolio.models import Asset, Transaction
from analytics import FinancialAnalyzer


class AssetSellAPIView(APIView):
    """POST /portfolio/api/assets/<asset_id>/sell/

    Body:
    {
        "sell_quantity": "1000.0000",
        "sell_price_per_unit": "350.00",
        "fees": "500.00"
    }

    Returns realized gain, transaction record, and updated asset snapshot.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, asset_id):
        asset = get_object_or_404(Asset, id=asset_id, portfolio__user=request.user)

        sell_quantity = Decimal(str(request.data.get("sell_quantity", "0")))
        sell_price_per_unit = Decimal(str(request.data.get("sell_price_per_unit", "0")))
        fees = Decimal(str(request.data.get("fees", "0")))

        if sell_quantity <= 0:
            return Response(
                {"error": "sell_quantity must be positive."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if sell_price_per_unit < 0:
            return Response(
                {"error": "sell_price_per_unit cannot be negative."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ------------------------------------------------------------------
        # 1️⃣  Build the buy-lots list from the asset's transaction history
        # ------------------------------------------------------------------
        buy_lots: list[tuple[Decimal, Decimal]] = []
        for tx in asset.transactions.filter(transaction_type=Transaction.TxType.BUY):
            lot_qty = tx.quantity
            lot_price = tx.price_per_unit
            if lot_qty > 0:
                buy_lots.append((lot_qty, lot_price))

        if not buy_lots:
            return Response(
                {"error": "No purchase records found for this asset."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ------------------------------------------------------------------
        # 2️⃣  Run the FIFO realized-gain calculator
        # ------------------------------------------------------------------
        realized_gain, new_lots = FinancialAnalyzer.calculate_fifo_realized_gain(
            buy_lots=buy_lots,
            sell_quantity=sell_quantity,
            sell_price_per_unit=sell_price_per_unit,
        )

        # ------------------------------------------------------------------
        # 3️⃣  Record a SELL transaction in the Django ORM
        # ------------------------------------------------------------------
        from datetime import date
        transaction_date = request.data.get("transaction_date")
        if transaction_date:
            from datetime import datetime
            transaction_date = datetime.strptime(transaction_date, "%Y-%m-%d").date()
        else:
            transaction_date = date.today()

        Transaction.objects.create(
            asset=asset,
            transaction_type=Transaction.TxType.SELL,
            transaction_date=transaction_date,
            quantity=sell_quantity,
            price_per_unit=sell_price_per_unit,
            fees=fees,
            notes=f"FIFO sell of {sell_quantity} units @ {sell_price_per_unit}/unit",
        )

        # ------------------------------------------------------------------
        # 4️⃣  Return the response
        # ------------------------------------------------------------------
        return Response(
            {
                "asset_id": asset.id,
                "asset_name": asset.name,
                "sell_quantity": str(sell_quantity),
                "sell_price_per_unit": str(sell_price_per_unit),
                "fees": str(fees),
                "realized_gain": str(realized_gain),
                "new_lots": [
                    {"quantity": str(lot[0]), "price_per_unit": str(lot[1])} for lot in new_lots
                ],
                "message": f"Sold {sell_quantity} units. Realized gain: PKR {realized_gain}.",
            },
            status=status.HTTP_200_OK,
        )
