#!/usr/bin/env python
"""
Export portfolio data from SQLite to JSON for migration to Neon.tech PostgreSQL.

This script exports:
- Portfolios (without user passwords)
- Assets and their specific types
- Valuations, transactions, incomes
- Market data (price snapshots, providers, mappings)
- Sync logs and health assessments
- Reports

SECURITY NOTE: User passwords are NOT exported. Users will need to be created fresh.
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from decimal import Decimal
from django.core import serializers
from django.apps import apps


class DecimalEncoder(json.JSONEncoder):
    """Handle Decimal serialization for JSON."""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


def export_portfolio_models():
    """Export portfolio app models to JSON."""
    output_dir = Path('exports')
    output_dir.mkdir(exist_ok=True)

    portfolio_models = [
        'Portfolio',
        'Asset',
        'Stock',
        'Bond',
        'Fund',
        'CashAccount',
        'Gold',
        'RealEstate',
        'AssetValuation',
        'Transaction',
        'Income',
        'HealthAssessment',
        'ScoreSetting',
        'FinancialReport',
        'MarketDataProvider',
        'AssetPriceMapping',
        'MarketPriceSnapshot',
        'DailyPortfolioValuation',
        'DailyAssetValuation',
        'PriceAlert',
        'SyncJobLog',
    ]

    exported_data = {
        'export_timestamp': datetime.now().isoformat(),
        'models': {},
        'summary': {}
    }

    total_records = 0

    for model_name in portfolio_models:
        try:
            model = apps.get_model('portfolio', model_name)
            count = model.objects.count()

            if count > 0:
                # Use Django's natural serializer
                data = serializers.serialize('natural', model.objects.all())
                exported_data['models'][model_name] = data

                # Also create a flattened version for easier import
                flat_data = []
                for obj in model.objects.all():
                    flat_obj = {'model': f'portfolio.{model_name}', 'pk': obj.pk, 'fields': {}}
                    for field in obj._meta.fields:
                        if field.name == 'user':
                            # Store user ID but note it's for reference only
                            flat_obj['fields'][field.name] = getattr(obj, field.name)
                        else:
                            value = getattr(obj, field.name)
                            if isinstance(value, Decimal):
                                value = str(value)
                            elif value is not None:
                                if hasattr(value, 'isoformat'):
                                    value = value.isoformat()
                            flat_obj['fields'][field.name] = value
                    flat_data.append(flat_obj)

                with open(output_dir / f'{model_name.lower()}.json', 'w') as f:
                    json.dump(flat_data, f, indent=2, cls=DecimalEncoder)

                total_records += count
                exported_data['summary'][model_name] = {'count': count}
                print(f"✓ Exported {model_name}: {count} records")

        except Exception as e:
            print(f"⚠ Warning: Could not export {model_name}: {e}")

    # Save combined file
    with open(output_dir / 'all_portfolio_data.json', 'w') as f:
        json.dump(exported_data, f, indent=2, cls=DecimalEncoder)

    print(f"\n{'='*60}")
    print(f"Export Complete: {total_records} total records")
    print(f"Files saved to: {output_dir.absolute()}/")
    print(f"{'='*60}")

    # List files
    print("\nExported files:")
    for f in sorted(output_dir.glob('*.json')):
        size = f.stat().st_size / 1024
        print(f"  {f.name}: {size:.1f} KB")

    return total_records


if __name__ == "__main__":
    export_portfolio_models()