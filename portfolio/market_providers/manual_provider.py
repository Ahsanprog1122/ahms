"""Manual Entry Data Provider.

For assets with no automated market data source:
- Vehicles (cars, motorcycles)
- Physical assets (jewelry, art, collectibles)
- Cash equivalents not covered by forex
- Custom/manual valuations
"""

import re
from decimal import Decimal
from datetime import date, time
from typing import Dict, List, Optional

from .base import MarketDataProviderBase, PriceQuote, ProviderError


class ManualDataProvider(MarketDataProviderBase):
    """Provider for manually-entered asset valuations.

    This provider doesn't fetch from external APIs. It validates
    and packages user-provided manual valuations into PriceQuote objects.

    Use cases:
    - Vehicles (no reliable automated pricing in Pakistan)
    - Jewelry, precious items
    - Art, collectibles
    - Foreign cash holdings
    - Private equity / unlisted shares
    - Any asset requiring human appraisal
    """

    SUPPORTED_ASSET_TYPES = [
        "vehicle_car",
        "vehicle_motorcycle",
        "vehicle_commercial",
        "jewelry_gold",
        "jewelry_diamond",
        "jewelry_other",
        "collectible_art",
        "collectible_antique",
        "collectible_other",
        "cash_foreign",
        "private_equity",
        "unlisted_shares",
        "other_physical",
    ]

    def __init__(self, **kwargs):
        super().__init__(
            name="Manual Entry",
            base_url="",  # No external API
            timeout=kwargs.get("timeout", 5),
            rate_limit=kwargs.get("rate_limit", 1000),
            configuration=kwargs.get("configuration", {})
        )

    def validate_identifier(self, identifier: str) -> bool:
        """Validate manual entry identifier format.

        Format: TYPE:UNIQUE_ID
        Example: VEHICLE_CAR:TOYOTA_COROLLA_2020_ABC123
        """
        if not identifier:
            return False

        parts = identifier.split(":", 1)
        if len(parts) != 2:
            return False

        asset_type = parts[0].lower()
        return asset_type in [t.lower() for t in self.SUPPORTED_ASSET_TYPES]

    def fetch_price(self, identifier: str) -> PriceQuote:
        """Manual provider doesn't fetch - raises error indicating manual entry required.

        Use submit_manual_valuation() instead for providing manual prices.
        """
        raise ProviderError(
            "Manual provider does not fetch automatically. Use submit_manual_valuation().",
            provider=self.name,
            recoverable=False
        )

    def fetch_batch(self, identifiers: List[str]) -> Dict[str, PriceQuote]:
        """All manual entries return None (require manual input)."""
        return {ident: None for ident in identifiers}

    def submit_manual_valuation(self, identifier: str, value: Decimal,
                                 valuation_date: date, valuer_name: str,
                                 asset_description: str = "",
                                 condition: str = "good",
                                 mileage_km: int = None,
                                 documents: List[str] = None,
                                 depreciation_rate: Decimal = None) -> PriceQuote:
        """Submit a manual valuation for an asset.

        Args:
            identifier: Asset identifier (e.g., VEHICLE_CAR:TOYOTA_COROLLA_2020)
            value: Current market value in PKR
            valuation_date: Date of valuation
            valuer_name: Name of person/entity providing valuation
            asset_description: Description of the asset
            condition: Condition rating (excellent/good/fair/poor)
            mileage_km: For vehicles
            documents: List of document references (receipts, appraisals, etc.)
            depreciation_rate: Annual depreciation rate % (for vehicles)

        Returns:
            PriceQuote with manual valuation data
        """
        if not self.validate_identifier(identifier):
            raise ProviderError(f"Invalid manual identifier: {identifier}", provider=self.name)

        if value <= 0:
            raise ProviderError("Valuation must be positive", provider=self.name)

        asset_type = identifier.split(":")[0].lower()

        # Build detailed raw_data
        raw_data = {
            "source": "manual_valuation",
            "identifier": identifier,
            "asset_type": asset_type,
            "valuation_date": valuation_date.isoformat(),
            "valuer_name": valuer_name,
            "asset_description": asset_description,
            "condition": condition,
            "documents": documents or [],
            "note": "Manual valuation - requires periodic review",
        }

        if mileage_km is not None:
            raw_data["mileage_km"] = mileage_km

        if depreciation_rate is not None:
            raw_data["depreciation_rate_annual_pct"] = str(depreciation_rate)

        # Add asset-type specific fields
        if asset_type.startswith("vehicle"):
            raw_data["category"] = "vehicle"
            # Calculate depreciated value estimate if purchase info available
            if depreciation_rate and depreciation_rate > 0:
                # This could be enhanced with purchase date/price
                pass

        elif asset_type.startswith("jewelry"):
            raw_data["category"] = "jewelry"

        elif asset_type.startswith("collectible"):
            raw_data["category"] = "collectible"

        elif asset_type == "cash_foreign":
            raw_data["category"] = "cash_foreign"

        return PriceQuote(
            price=value,
            currency="PKR",
            unit="total value",
            source="manual",
            is_verified=False,  # Manual entries are never auto-verified
            raw_data=raw_data
        )

    def submit_vehicle_valuation(self, make: str, model: str, year: int,
                                  variant: str = "", registration: str = "",
                                  mileage_km: int = 0, condition: str = "good",
                                  value: Decimal = None, valuation_date: date = None,
                                  valuer_name: str = "", documents: List[str] = None) -> PriceQuote:
        """Convenience method for vehicle valuations.

        Creates identifier: VEHICLE_CAR:MAKE_MODEL_YEAR_VARIANT
        """
        if valuation_date is None:
            valuation_date = date.today()

        identifier_parts = ["VEHICLE_CAR", make.upper(), model.upper(), str(year)]
        if variant:
            identifier_parts.append(variant.upper())
        if registration:
            identifier_parts.append(registration.upper())
        identifier = ":".join(identifier_parts)

        description = f"{year} {make} {model}"
        if variant:
            description += f" {variant}"
        if registration:
            description += f" ({registration})"

        # If value not provided, this signals an estimate is needed
        if value is None:
            raise ProviderError("Vehicle value must be provided", provider=self.name)

        return self.submit_manual_valuation(
            identifier=identifier,
            value=value,
            valuation_date=valuation_date,
            valuer_name=valuer_name,
            asset_description=description,
            condition=condition,
            mileage_km=mileage_km,
            documents=documents,
            depreciation_rate=Decimal("15")  # Typical 15% annual for cars
        )

    def submit_jewelry_valuation(self, metal: str, weight_grams: Decimal,
                                  purity: str = "24K", gemstones: List[Dict] = None,
                                  value: Decimal = None, valuation_date: date = None,
                                  valuer_name: str = "", documents: List[str] = None) -> PriceQuote:
        """Convenience method for jewelry valuations."""
        if valuation_date is None:
            valuation_date = date.today()

        identifier = f"JEWELRY_{metal.upper()}:{weight_grams}G_{purity.upper()}"

        description = f"{weight_grams}g {metal} {purity}"
        if gemstones:
            gems_desc = ", ".join([f"{g.get('type','')} {g.get('carat','')}ct" for g in gemstones])
            description += f" with {gems_desc}"

        if value is None:
            raise ProviderError("Jewelry value must be provided", provider=self.name)

        raw_data = {
            "metal": metal,
            "weight_grams": str(weight_grams),
            "purity": purity,
            "gemstones": gemstones or [],
        }

        return self.submit_manual_valuation(
            identifier=identifier,
            value=value,
            valuation_date=valuation_date,
            valuer_name=valuer_name,
            asset_description=description,
            condition="excellent",
            documents=documents,
        )

    def get_supported_types(self) -> List[str]:
        """Return list of supported manual asset types."""
        return self.SUPPORTED_ASSET_TYPES.copy()