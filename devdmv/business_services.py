"""
Business logic services for subscription management and usage tracking
"""
from decimal import Decimal
from datetime import datetime, timedelta
from django.utils import timezone
from django.conf import settings
from django.db.models import Sum, Q
from devdmv.models import User, Project, ProjectFeature, FeatureUsage, UserSubscription, PlanLimit, SubscriptionInvoice


class UsageTrackingService:
    """Service for tracking and managing feature usage"""
    
    @staticmethod
    def record_usage(user, project, feature_slug, usage_type, quantity, metadata=None):
        """Record usage of a feature"""
        try:
            feature = ProjectFeature.objects.get(slug=feature_slug)
            
            # Get current billing period
            billing_start, billing_end = UsageTrackingService._get_current_billing_period(user)
            
            # Get unit cost for this feature
            unit_cost = UsageTrackingService._get_unit_cost(user, feature, usage_type)
            
            # Create usage record
            usage = FeatureUsage.objects.create(
                user=user,
                project=project,
                feature=feature,
                usage_type=usage_type,
                quantity=Decimal(str(quantity)),
                unit_cost=unit_cost,
                billing_period_start=billing_start,
                billing_period_end=billing_end,
                metadata=metadata or {}
            )
            
            return usage
            
        except ProjectFeature.DoesNotExist:
            raise ValueError(f"Feature '{feature_slug}' not found")
    
    @staticmethod
    def get_monthly_usage(user, feature_slug=None, usage_type=None):
        """Get usage for current month"""
        billing_start, billing_end = UsageTrackingService._get_current_billing_period(user)
        
        query = FeatureUsage.objects.filter(
            user=user,
            billing_period_start=billing_start,
            billing_period_end=billing_end
        )
        
        if feature_slug:
            query = query.filter(feature__slug=feature_slug)
        
        if usage_type:
            query = query.filter(usage_type=usage_type)
        
        return query.aggregate(
            total_quantity=Sum('quantity'),
            total_cost=Sum('total_cost')
        )
    
    @staticmethod
    def check_usage_limits(user, feature_slug, usage_type, additional_quantity=1):
        """Check if user can use additional quantity without exceeding limits"""
        try:
            subscription = user.subscriptions.filter(is_active=True).first()
            if not subscription:
                return {'allowed': False, 'reason': 'No active subscription'}
            
            # Get current usage
            current_usage = UsageTrackingService.get_monthly_usage(
                user, feature_slug, usage_type
            )
            current_quantity = current_usage['total_quantity'] or 0
            
            # Get plan limits
            plan_limits = getattr(settings, 'SUBSCRIPTION_PLAN_LIMITS', {})
            user_plan_limits = plan_limits.get(subscription.subscription_plan, {})
            
            # Map usage_type to plan limit key
            limit_key_mapping = {
                'api_call': 'api_calls_monthly',
                'email_sent': 'email_sends_monthly',
                'storage_mb': 'storage_gb',
                'bandwidth_gb': 'bandwidth_gb',
                'custom_domain': 'custom_domains',
                'user_account': 'users',
            }
            
            limit_key = limit_key_mapping.get(usage_type)
            if not limit_key:
                return {'allowed': True, 'reason': 'No limit defined for this usage type'}
            
            limit = user_plan_limits.get(limit_key)
            if limit is None:
                return {'allowed': True, 'reason': 'Unlimited usage'}
            
            # Convert storage from MB to GB if needed
            if usage_type == 'storage_mb':
                current_quantity = current_quantity / 1024  # Convert MB to GB
            
            total_after_usage = current_quantity + additional_quantity
            
            if total_after_usage <= limit:
                return {
                    'allowed': True,
                    'remaining': limit - current_quantity,
                    'limit': limit,
                    'current': current_quantity
                }
            else:
                overage = total_after_usage - limit
                overage_cost = UsageTrackingService._calculate_overage_cost(usage_type, overage)
                
                return {
                    'allowed': False,
                    'reason': 'Usage limit exceeded',
                    'limit': limit,
                    'current': current_quantity,
                    'overage': overage,
                    'overage_cost': overage_cost
                }
                
        except Exception as e:
            return {'allowed': False, 'reason': f'Error checking limits: {str(e)}'}
    
    @staticmethod
    def _get_current_billing_period(user):
        """Get current billing period start and end dates"""
        subscription = user.subscriptions.filter(is_active=True).first()
        if subscription and subscription.subscription_start_date:
            # Calculate billing period based on subscription start date
            start_date = subscription.subscription_start_date
            now = timezone.now()
            
            # Find the current billing cycle
            months_since_start = (now.year - start_date.year) * 12 + (now.month - start_date.month)
            
            billing_start = start_date.replace(
                year=start_date.year + months_since_start // 12,
                month=start_date.month + months_since_start % 12
            )
            
            # Calculate next month
            if billing_start.month == 12:
                billing_end = billing_start.replace(year=billing_start.year + 1, month=1)
            else:
                billing_end = billing_start.replace(month=billing_start.month + 1)
            
            return billing_start, billing_end
        else:
            # Default to calendar month
            now = timezone.now()
            billing_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            
            if billing_start.month == 12:
                billing_end = billing_start.replace(year=billing_start.year + 1, month=1)
            else:
                billing_end = billing_start.replace(month=billing_start.month + 1)
            
            return billing_start, billing_end
    
    @staticmethod
    def _get_unit_cost(user, feature, usage_type):
        """Get unit cost for feature usage"""
        subscription = user.subscriptions.filter(is_active=True).first()
        if not subscription:
            return Decimal('0')
        
        # Check if feature is included in plan
        try:
            plan_limit = PlanLimit.objects.get(
                plan_name=subscription.subscription_plan,
                feature=feature
            )
            if plan_limit.is_included:
                return Decimal('0')
            else:
                return plan_limit.overage_cost_per_unit
        except PlanLimit.DoesNotExist:
            # Use default overage pricing
            overage_pricing = getattr(settings, 'OVERAGE_PRICING', {})
            return Decimal(str(overage_pricing.get(usage_type, 0)))
    
    @staticmethod
    def _calculate_overage_cost(usage_type, overage_quantity):
        """Calculate cost for overage usage"""
        overage_pricing = getattr(settings, 'OVERAGE_PRICING', {})
        unit_cost = Decimal(str(overage_pricing.get(usage_type, 0)))
        return unit_cost * Decimal(str(overage_quantity))


class FeatureSelectionService:
    """Service to handle smart feature selection and pricing guidance"""
    
    @staticmethod
    def analyze_feature_request(user, feature_slug):
        """
        Analyze what happens when a user requests a specific feature
        Returns detailed guidance and business logic
        """
        from devdmv.pricing_calculator import PricingCalculatorService
        
        try:
            feature = ProjectFeature.objects.get(slug=feature_slug)
        except ProjectFeature.DoesNotExist:
            return {'error': f'Feature "{feature_slug}" not found'}
        
        subscription = user.subscriptions.filter(is_active=True).first()
        
        analysis = {
            'feature': {
                'name': feature.name,
                'price': float(feature.price),
                'pricing_type': feature.pricing_type,
                'category': feature.category.name if feature.category else 'Uncategorized'
            },
            'user': {
                'plan': subscription.subscription_plan if subscription else 'No Plan',
                'monthly_cost': 0
            },
            'business_logic': {},
            'recommendations': [],
            'next_steps': []
        }
        
        # Get current plan costs
        plan_prices = {'Starter': 9.00, 'Pro': 19.00, 'E-Commerce': 49.00}
        if subscription:
            analysis['user']['monthly_cost'] = plan_prices.get(subscription.subscription_plan, 0)
        
        # Analyze specific scenario
        if feature.pricing_type == 'one-time':
            analysis['business_logic'] = FeatureSelectionService._analyze_one_time_feature(
                user, feature, subscription
            )
        elif feature.pricing_type == 'recurring':
            analysis['business_logic'] = FeatureSelectionService._analyze_recurring_feature(
                user, feature, subscription
            )
        elif feature.pricing_type == 'included':
            analysis['business_logic'] = {
                'type': 'included',
                'charge_today': 0,
                'charge_monthly': 0,
                'message': f"{feature.name} is included in your plan at no extra cost!"
            }
        
        # Add smart recommendations
        analysis['recommendations'] = FeatureSelectionService._get_smart_recommendations(
            user, feature, analysis['business_logic']
        )
        
        # Add clear next steps
        analysis['next_steps'] = FeatureSelectionService._get_next_steps(
            analysis['business_logic'], analysis['recommendations']
        )
        
        return analysis
    
    @staticmethod
    def _analyze_one_time_feature(user, feature, subscription):
        """Analyze one-time feature purchase scenarios"""
        plan_name = subscription.subscription_plan if subscription else 'No Plan'
        
        business_logic = {
            'type': 'one-time',
            'charge_today': float(feature.price),
            'charge_monthly': 0,
            'message': f"One-time payment of ${feature.price} for {feature.name}",
            'compatible_with_plan': True,
            'plan_upgrade_recommended': False
        }
        
        # Special logic for e-commerce features
        if feature.category and feature.category.name == 'E-Commerce':
            if plan_name == 'Starter':
                # Starter plan limitations for e-commerce
                plan_limits = settings.SUBSCRIPTION_PLAN_LIMITS.get('Starter', {})
                
                limitations = []
                if plan_limits.get('storage_gb', 0) < 25:
                    limitations.append(f"Limited storage ({plan_limits.get('storage_gb')}GB) - e-commerce needs more for product images")
                if plan_limits.get('api_calls_monthly', 0) < 10000:
                    limitations.append(f"Limited API calls ({plan_limits.get('api_calls_monthly')}) - payments and inventory use APIs")
                if plan_limits.get('custom_domains', 0) == 0:
                    limitations.append("No custom domain - important for professional online stores")
                
                if limitations:
                    business_logic.update({
                        'compatible_with_plan': False,
                        'plan_upgrade_recommended': True,
                        'limitations': limitations,
                        'message': f"${feature.price} one-time + plan upgrade recommended for best results"
                    })
                    
                    # Calculate potential savings with E-Commerce plan
                    ecommerce_features_cost = FeatureSelectionService._calculate_ecommerce_features_cost()
                    if ecommerce_features_cost > 49.00:  # E-Commerce plan monthly cost
                        business_logic.update({
                            'savings_with_upgrade': ecommerce_features_cost - 49.00,
                            'message': f"E-Commerce plan (${49}/month) includes most e-commerce features - saves money long-term"
                        })
        
        return business_logic
    
    @staticmethod
    def _analyze_recurring_feature(user, feature, subscription):
        """Analyze recurring feature scenarios"""
        return {
            'type': 'recurring',
            'charge_today': 0,
            'charge_monthly': float(feature.price),
            'message': f"${feature.price}/month recurring charge for {feature.name}",
            'compatible_with_plan': True,
            'cancellable': True
        }
    
    @staticmethod
    def _calculate_ecommerce_features_cost():
        """Calculate the total cost of typical e-commerce features if purchased separately"""
        typical_ecommerce_features = [
            'online-store-setup',  # $100 one-time
            'inventory-management',  # $15/month
            'abandoned-cart-recovery',  # $12/month
            'email-marketing',  # $15/month (for e-commerce)
            'seo-optimization',  # $12/month
            'payment-processing'  # Included usually
        ]
        
        total_monthly = 0
        total_one_time = 0
        
        for feature_slug in typical_ecommerce_features:
            try:
                feature = ProjectFeature.objects.get(slug=feature_slug)
                if feature.pricing_type == 'recurring':
                    total_monthly += float(feature.price)
                elif feature.pricing_type == 'one-time':
                    total_one_time += float(feature.price)
            except ProjectFeature.DoesNotExist:
                continue
        
        return total_monthly  # Return monthly cost for comparison
    
    @staticmethod
    def _get_smart_recommendations(user, feature, business_logic):
        """Get smart recommendations based on the business logic analysis"""
        recommendations = []
        
        if business_logic.get('plan_upgrade_recommended'):
            if feature.category and feature.category.name == 'E-Commerce':
                recommendations.append({
                    'type': 'plan_upgrade',
                    'plan': 'E-Commerce',
                    'reason': 'Designed for online stores with all e-commerce features included',
                    'monthly_cost': 49.00,
                    'benefits': [
                        'Most e-commerce features included (saves $30-50/month)',
                        '100GB storage for product images',
                        '100,000 API calls for payment processing',
                        '10 custom domains',
                        'Priority support for your online store'
                    ],
                    'saves_money': business_logic.get('savings_with_upgrade', 0) > 0
                })
                
                recommendations.append({
                    'type': 'plan_upgrade',
                    'plan': 'Pro',
                    'reason': 'Better limits for growing businesses',
                    'monthly_cost': 19.00,
                    'benefits': [
                        '25GB storage (vs 5GB in Starter)',
                        '10,000 API calls (vs 1,000)',
                        '3 custom domains',
                        'Better for small e-commerce sites'
                    ],
                    'compromise': True
                })
        
        # Add feature-specific recommendations
        if feature.pricing_type == 'one-time' and float(feature.price) > 50:
            recommendations.append({
                'type': 'payment_plan',
                'message': f"Consider spreading the ${feature.price} cost over 3 months",
                'monthly_equivalent': round(float(feature.price) / 3, 2)
            })
        
        return recommendations
    
    @staticmethod
    def _get_next_steps(business_logic, recommendations):
        """Get clear next steps for the user"""
        next_steps = []
        
        if business_logic['type'] == 'one-time':
            if business_logic.get('plan_upgrade_recommended'):
                next_steps.extend([
                    "1. Consider upgrading your plan first for better value",
                    "2. Or proceed with current plan + feature purchase",
                    "3. You can upgrade your plan later if needed"
                ])
            else:
                next_steps.extend([
                    f"1. Pay ${business_logic['charge_today']} one-time fee",
                    "2. Feature will be activated within 24 hours",
                    "3. No ongoing monthly charges for this feature"
                ])
        
        elif business_logic['type'] == 'recurring':
            next_steps.extend([
                "1. Feature activates immediately upon payment",
                f"2. ${business_logic['charge_monthly']}/month will be added to your bill",
                "3. Cancel anytime from your dashboard"
            ])
        
        elif business_logic['type'] == 'included':
            next_steps.extend([
                "1. This feature is already included in your plan!",
                "2. Activate it from your dashboard at no extra cost",
                "3. Enjoy the feature as part of your subscription"
            ])
        
        return next_steps


class SubscriptionBillingService:
    """Service for handling subscription billing and invoicing"""
    
    @staticmethod
    def calculate_monthly_bill(user, billing_start=None, billing_end=None):
        """Calculate monthly bill including usage charges"""
        if not billing_start or not billing_end:
            billing_start, billing_end = UsageTrackingService._get_current_billing_period(user)
        
        subscription = user.subscriptions.filter(is_active=True).first()
        if not subscription:
            return None
        
        # Base subscription cost
        base_cost = subscription.base_price
        
        # Get usage for billing period
        usage_records = FeatureUsage.objects.filter(
            user=user,
            billing_period_start=billing_start,
            billing_period_end=billing_end
        )
        
        # Calculate usage charges
        usage_charges = usage_records.aggregate(Sum('total_cost'))['total_cost__sum'] or Decimal('0')
        
        # Calculate overage charges
        overage_charges = SubscriptionBillingService._calculate_overage_charges(
            user, billing_start, billing_end
        )
        
        return {
            'base_cost': base_cost,
            'usage_charges': usage_charges,
            'overage_charges': overage_charges,
            'total': base_cost + usage_charges + overage_charges,
            'billing_period_start': billing_start,
            'billing_period_end': billing_end
        }
    
    @staticmethod
    def _calculate_overage_charges(user, billing_start, billing_end):
        """Calculate overage charges for the billing period"""
        subscription = user.subscriptions.filter(is_active=True).first()
        if not subscription:
            return Decimal('0')
        
        plan_limits = getattr(settings, 'SUBSCRIPTION_PLAN_LIMITS', {})
        user_limits = plan_limits.get(subscription.subscription_plan, {})
        overage_pricing = getattr(settings, 'OVERAGE_PRICING', {})
        
        total_overage = Decimal('0')
        
        # Get usage summary for period
        usage_summary = FeatureUsage.objects.filter(
            user=user,
            billing_period_start=billing_start,
            billing_period_end=billing_end
        ).values('usage_type').annotate(
            total_quantity=Sum('quantity')
        )
        
        # Check each usage type for overages
        for usage in usage_summary:
            usage_type = usage['usage_type']
            total_quantity = usage['total_quantity']
            
            # Map to plan limit key
            limit_mapping = {
                'api_call': 'api_calls_monthly',
                'email_sent': 'email_sends_monthly',
                'storage_mb': 'storage_gb',
                'bandwidth_gb': 'bandwidth_gb',
                'custom_domain': 'custom_domains',
                'user_account': 'users',
            }
            
            limit_key = limit_mapping.get(usage_type)
            if not limit_key:
                continue
            
            limit = user_limits.get(limit_key)
            if limit is None:  # Unlimited
                continue
            
            # Convert storage if needed
            if usage_type == 'storage_mb':
                total_quantity = total_quantity / 1024
            
            if total_quantity > limit:
                overage_quantity = total_quantity - limit
                unit_cost = Decimal(str(overage_pricing.get(usage_type, 0)))
                total_overage += overage_quantity * unit_cost
        
        return total_overage


class PlanUpgradeService:
    """Service for handling plan upgrades and downgrades"""
    
    @staticmethod
    def can_downgrade_to_plan(user, target_plan):
        """Check if user can downgrade to a specific plan"""
        current_usage = UsageTrackingService.get_monthly_usage(user)
        target_limits = getattr(settings, 'SUBSCRIPTION_PLAN_LIMITS', {}).get(target_plan, {})
        
        # Check each limit
        violations = []
        
        # Check projects count
        project_count = user.project_set.filter(is_active=True).count()
        if project_count > target_limits.get('projects', 0):
            violations.append(f"Too many projects: {project_count} > {target_limits['projects']}")
        
        # Add other limit checks as needed
        
        return {
            'can_downgrade': len(violations) == 0,
            'violations': violations
        }
    
    @staticmethod
    def calculate_upgrade_cost(user, target_plan, billing_cycle='monthly'):
        """Calculate prorated cost for plan upgrade"""
        current_subscription = user.subscriptions.filter(is_active=True).first()
        if not current_subscription:
            return None
        
        # Get plan pricing from settings or database
        plan_pricing = {
            'Starter': {'monthly': 9.00, 'yearly': 90.00},
            'Pro': {'monthly': 19.00, 'yearly': 190.00},
            'E-Commerce': {'monthly': 49.00, 'yearly': 490.00},
        }
        
        current_cost = Decimal(str(plan_pricing.get(current_subscription.subscription_plan, {}).get(billing_cycle, 0)))
        target_cost = Decimal(str(plan_pricing.get(target_plan, {}).get(billing_cycle, 0)))
        
        # Calculate prorated amount
        if current_subscription.renewal_date:
            days_remaining = (current_subscription.renewal_date - timezone.now()).days
            days_in_period = 30 if billing_cycle == 'monthly' else 365
            
            prorated_current = current_cost * (days_remaining / days_in_period)
            prorated_target = target_cost * (days_remaining / days_in_period)
            
            upgrade_cost = prorated_target - prorated_current
            
            return {
                'upgrade_cost': max(upgrade_cost, Decimal('0')),
                'days_remaining': days_remaining,
                'current_plan_cost': current_cost,
                'target_plan_cost': target_cost,
                'prorated_amount': prorated_target
            }
        
        return None
