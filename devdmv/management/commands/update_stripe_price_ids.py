from django.core.management.base import BaseCommand
from django.conf import settings
from devdmv.models import ProjectFeature


class Command(BaseCommand):
    help = 'Update Stripe price IDs for existing features based on settings configuration'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be updated without making changes',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Update price IDs even if they already exist',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        force = options['force']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be made'))
        
        # Get all features
        features = ProjectFeature.objects.all()
        updated_count = 0
        
        self.stdout.write(f'Processing {features.count()} features...\n')
        
        for feature in features:
            old_price_id = feature.stripe_price_id
            feature_key = feature.slug.replace('-', '_')
            
            # Determine new price ID based on pricing type
            if feature.pricing_type == 'recurring':
                new_price_id = getattr(settings, 'STRIPE_FEATURE_PRICE_IDS', {}).get(feature_key)
            elif feature.pricing_type == 'one-time':
                onetime_key = f"{feature_key}_onetime"
                new_price_id = getattr(settings, 'STRIPE_FEATURE_PRICE_IDS', {}).get(onetime_key)
            else:
                # Skip included/freemium features
                continue
            
            # Check if we should update
            should_update = False
            if not old_price_id:
                should_update = True
                reason = "No existing price ID"
            elif force and new_price_id and new_price_id != old_price_id:
                should_update = True
                reason = "Force update requested"
            elif new_price_id and old_price_id.startswith('price_') and not old_price_id.startswith('price_test_'):
                # Only update auto-generated IDs, not real Stripe IDs
                should_update = True
                reason = "Auto-generated ID found"
            
            if should_update and new_price_id:
                self.stdout.write(
                    f'Feature: {feature.name} ({feature.pricing_type})\n'
                    f'  Slug: {feature.slug}\n'
                    f'  Old: {old_price_id or "None"}\n'
                    f'  New: {new_price_id}\n'
                    f'  Reason: {reason}\n'
                )
                
                if not dry_run:
                    feature.stripe_price_id = new_price_id
                    feature.save()
                    updated_count += 1
                    self.stdout.write(self.style.SUCCESS('  ✓ Updated\n'))
                else:
                    self.stdout.write(self.style.WARNING('  → Would update\n'))
                    
            elif new_price_id is None:
                self.stdout.write(
                    self.style.WARNING(
                        f'Feature: {feature.name} ({feature.pricing_type})\n'
                        f'  Missing price ID in settings for key: {feature_key}\n'
                    )
                )
            else:
                self.stdout.write(
                    f'Feature: {feature.name} ({feature.pricing_type})\n'
                    f'  Current: {old_price_id}\n'
                    f'  Skipped: Already has valid price ID\n'
                )
        
        if dry_run:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nDRY RUN COMPLETE: Would update {updated_count} features'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nCOMPLETE: Updated {updated_count} features'
                )
            )
        
        # Show summary of settings
        self.stdout.write(f'\nCurrent STRIPE_FEATURE_PRICE_IDS in settings:')
        feature_price_ids = getattr(settings, 'STRIPE_FEATURE_PRICE_IDS', {})
        for key, price_id in feature_price_ids.items():
            self.stdout.write(f'  {key}: {price_id}')
        
        if not feature_price_ids:
            self.stdout.write(
                self.style.ERROR(
                    '  No STRIPE_FEATURE_PRICE_IDS found in settings!'
                )
            )
