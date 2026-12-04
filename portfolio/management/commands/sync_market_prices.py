"""Management command to synchronize live Pakistani market prices."""

from django.core.management.base import BaseCommand
from django.utils import timezone

from portfolio.models import Portfolio, MarketDataProvider, SyncJobLog
from portfolio.market_sync import MarketDataService


class Command(BaseCommand):
    help = "Synchronizes latest market prices for all portfolios from Pakistani market feeds."

    def add_arguments(self, parser):
        parser.add_argument(
            "--portfolio-id",
            type=int,
            help="Sync only a specific portfolio by ID",
        )
        parser.add_argument(
            "--provider",
            type=str,
            help="Sync only using a specific provider type (psx, mufap, gold, forex, bonds, real_estate)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Fetch prices but don't save to database",
        )

    def handle(self, *args, **options):
        portfolio_id = options.get("portfolio_id")
        provider_filter = options.get("provider")
        dry_run = options.get("dry_run")

        self.stdout.write(self.style.NOTICE("Starting Pakistani market data synchronization..."))

        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN MODE - No data will be saved"))

        # Get portfolios to sync
        if portfolio_id:
            portfolios = Portfolio.objects.filter(id=portfolio_id)
            if not portfolios.exists():
                self.stderr.write(self.style.ERROR(f"Portfolio with ID {portfolio_id} not found"))
                return
        else:
            portfolios = Portfolio.objects.all()

        # Initialize service
        service = MarketDataService()

        # Create master sync job log
        master_log = SyncJobLog.objects.create(
            job_type="scheduled",
            status="in_progress",
            started_at=timezone.now(),
        )

        total_synced = 0
        total_failed = 0
        total_alerts = 0
        all_errors = []

        for portfolio in portfolios:
            self.stdout.write(f"Syncing portfolio: {portfolio.name} (User: {portfolio.user.username})")

            # Create sub-job log
            job_log = SyncJobLog.objects.create(
                job_type="portfolio_sync",
                portfolio=portfolio,
                status="in_progress",
                started_at=timezone.now(),
                parent_job=master_log,
            )

            try:
                if dry_run:
                    # Just fetch without saving
                    results = service.fetch_batch_for_portfolio(portfolio)
                    synced = sum(1 for v in results.values() if v is not None)
                    failed = sum(1 for v in results.values() if v is None)
                    self.stdout.write(f"  Would sync: {synced} assets, {failed} failed")
                else:
                    result = service.sync_portfolio_prices(portfolio, job_log)
                    total_synced += result["synced_assets"]
                    total_failed += result["failed_assets"]
                    total_alerts += result["alerts_generated"]
                    all_errors.extend(result["errors"])

                    self.stdout.write(
                        self.style.SUCCESS(
                            f"  Synced: {result['synced_assets']}, "
                            f"Failed: {result['failed_assets']}, "
                            f"Alerts: {result['alerts_generated']}"
                        )
                    )

                    for err in result["errors"]:
                        self.stderr.write(self.style.WARNING(f"  Warning: {err}"))

            except Exception as e:
                job_log.status = "failed"
                job_log.errors = str(e)
                job_log.completed_at = timezone.now()
                job_log.save()
                self.stderr.write(self.style.ERROR(f"  Error syncing portfolio {portfolio.name}: {e}"))
                all_errors.append(f"Portfolio {portfolio.name}: {e}")

        # Update master log
        master_log.total_assets = total_synced + total_failed
        master_log.assets_succeeded = total_synced
        master_log.assets_failed = total_failed
        master_log.assets_skipped = 0
        master_log.error_summary = "\n".join(all_errors) if all_errors else ""
        master_log.detailed_errors = all_errors
        master_log.completed_at = timezone.now()
        master_log.duration_seconds = (timezone.now() - master_log.started_at).total_seconds()
        master_log.status = "completed" if total_failed == 0 else "partial"
        master_log.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"\nSynchronization complete!"
                f"\n  Total assets synced: {total_synced}"
                f"\n  Total assets failed: {total_failed}"
                f"\n  Total alerts generated: {total_alerts}"
                f"\n  Duration: {master_log.duration_seconds:.1f}s"
            )
        )