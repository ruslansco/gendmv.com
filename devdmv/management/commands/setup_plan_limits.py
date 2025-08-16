from django.core.management.base import BaseCommand
from django.conf import settings
from devdmv.models import ProjectFeature, PlanLimit


class Command(BaseCommand):
    help = 'Create plan limits for all features based on business model configuration'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be created without making changes',
        )
        parser.add_argument(
            '--update-existing',
            action='store_true',
            help='Update existing plan limits',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        update_existing = options['update_existing']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be made'))
        
        # Get plan limits configuration
        plan_limits_config = getattr(settings, 'SUBSCRIPTION_PLAN_LIMITS', {})
        overage_pricing = getattr(settings, 'OVERAGE_PRICING', {})
        
        if not plan_limits_config:
            self.stdout.write(
                self.style.ERROR('No SUBSCRIPTION_PLAN_LIMITS found in settings!')
            )
            return
        
        plans = ['Starter', 'Pro', 'E-Commerce']
        features = ProjectFeature.objects.all()
        
        self.stdout.write(f'Processing {features.count()} features for {len(plans)} plans...\n')
        
        created_count = 0
        updated_count = 0
        
        for plan in plans:
            self.stdout.write(f'Processing plan: {plan}')
            plan_config = plan_limits_config.get(plan, {})
            
            for feature in features:
                # Determine if feature should have limits based on its type
                limit_value = None
                overage_cost = 0
                is_included = False
                requires_upgrade = False
                
                # Map feature to plan limits based on feature slug
                feature_slug = feature.slug.replace('-', '_')
                
                # Define feature inclusion rules
                if feature.pricing_type == 'included':
                    is_included = True
                elif feature.pricing_type in ['one-time', 'recurring']:
                    # Check if it's a basic feature included in higher plans
                    if plan == 'E-Commerce':
                        is_included = True  # Most features included in E-Commerce
                    elif plan == 'Pro' and feature.tier_level in ['basic']:
                        is_included = True  # Basic features included in Pro
                    elif plan == 'Starter' and feature.tier_level == 'basic' and feature.price <= 5:
                        is_included = True  # Very basic features in Starter
                    else:
                        requires_upgrade = True
                
                # Set specific limits for metered features
                if 'api' in feature_slug:
                    limit_value = plan_config.get('api_calls_monthly')
                    overage_cost = overage_pricing.get('api_calls', 0)
                elif 'email' in feature_slug:
                    limit_value = plan_config.get('email_sends_monthly')
                    overage_cost = overage_pricing.get('email_sends', 0)
                elif 'storage' in feature_slug:
                    limit_value = plan_config.get('storage_gb')
                    overage_cost = overage_pricing.get('storage_gb', 0)
                elif 'domain' in feature_slug:
                    limit_value = plan_config.get('custom_domains')
                    overage_cost = overage_pricing.get('custom_domains', 0)
                
                # Check if plan limit already exists
                try:
                    plan_limit = PlanLimit.objects.get(plan_name=plan, feature=feature)
                    action = 'update' if update_existing else 'skip'
                    
                    if update_existing:
                        plan_limit.monthly_limit = limit_value
                        plan_limit.overage_cost_per_unit = overage_cost
                        plan_limit.is_included = is_included
                        plan_limit.requires_upgrade = requires_upgrade
                        
                        if not dry_run:
                            plan_limit.save()
                            updated_count += 1
                        
                        self.stdout.write(f'  {action}: {feature.name} - Included: {is_included}, Limit: {limit_value}')
                    else:
                        self.stdout.write(f'  skip: {feature.name} (already exists)')
                
                except PlanLimit.DoesNotExist:
                    # Create new plan limit
                    self.stdout.write(f'  create: {feature.name} - Included: {is_included}, Limit: {limit_value}')
                    
                    if not dry_run:
                        PlanLimit.objects.create(
                            plan_name=plan,
                            feature=feature,
                            monthly_limit=limit_value,
                            overage_cost_per_unit=overage_cost,
                            is_included=is_included,
                            requires_upgrade=requires_upgrade
                        )
                        created_count += 1
            
            self.stdout.write('')  # Empty line between plans
        
        if dry_run:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nDRY RUN COMPLETE: Would create {created_count} and update {updated_count} plan limits'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nCOMPLETE: Created {created_count} and updated {updated_count} plan limits'
                )
            )
        
        # Show summary of configuration
        self.stdout.write(f'\nPlan limits configuration:')
        for plan, limits in plan_limits_config.items():
            self.stdout.write(f'  {plan}: {limits}')
        
        self.stdout.write(f'\nOverage pricing:')
        for usage_type, cost in overage_pricing.items():
            self.stdout.write(f'  {usage_type}: ${cost}')
