"""
Pricing calculator service to make business model transparent for users
"""
from decimal import Decimal
from django.conf import settings
from django.utils import timezone
from gendmv.models import ProjectFeature, UserSubscription, PlanLimit
from gendmv.business_services import UsageTrackingService


class PricingCalculatorService:
    """Service to calculate and explain pricing transparently to users"""
    
    @staticmethod
    def calculate_feature_cost_for_user(user, feature_slug, explain=True):
        """
        Calculate the cost of adding a feature for a specific user
        Returns detailed breakdown and recommendations
        """
        try:
            feature = ProjectFeature.objects.get(slug=feature_slug)
        except ProjectFeature.DoesNotExist:
            return {'error': f'Feature "{feature_slug}" not found'}
        
        subscription = user.subscriptions.filter(is_active=True).first()
        
        result = {
            'feature': {
                'name': feature.name,
                'description': feature.description,
                'category': feature.category.name if feature.category else 'Uncategorized',
                'base_price': float(feature.price),
                'pricing_type': feature.pricing_type,
            },
            'user_plan': subscription.subscription_plan if subscription else 'No Plan',
            'recommendations': [],
            'cost_breakdown': {},
            'warnings': [],
            'total_cost': Decimal('0'),
        }
        
        # Handle different pricing types
        if feature.pricing_type == 'included':
            result['cost_breakdown']['feature_cost'] = 0
            result['total_cost'] = Decimal('0')
            result['message'] = f"✅ {feature.name} is included in your plan at no extra cost!"
            
        elif feature.pricing_type == 'one-time':
            result['cost_breakdown']['feature_cost'] = float(feature.price)
            result['total_cost'] = feature.price
            result['message'] = f"💰 {feature.name} is a one-time purchase of ${feature.price}"
            
            # Check if user's plan can handle e-commerce features
            if feature.category and feature.category.name == 'E-Commerce':
                result.update(PricingCalculatorService._analyze_ecommerce_compatibility(user, feature))
                
        elif feature.pricing_type == 'recurring':
            result['cost_breakdown']['monthly_feature_cost'] = float(feature.price)
            result['total_cost'] = feature.price
            result['message'] = f"🔄 {feature.name} costs ${feature.price}/month recurring"
            
            # Check usage limits
            usage_analysis = PricingCalculatorService._analyze_usage_compatibility(user, feature)
            result.update(usage_analysis)
        
        # Add plan upgrade recommendations
        result['upgrade_recommendations'] = PricingCalculatorService._get_upgrade_recommendations(
            user, feature
        )
        
        return result
    
    @staticmethod
    def _analyze_ecommerce_compatibility(user, feature):
        """Analyze if user's plan can handle e-commerce features effectively"""
        subscription = user.subscriptions.filter(is_active=True).first()
        plan_name = subscription.subscription_plan if subscription else 'No Plan'
        
        plan_limits = settings.SUBSCRIPTION_PLAN_LIMITS.get(plan_name, {})
        
        warnings = []
        recommendations = []
        
        # Check storage (e-commerce needs more storage for product images)
        storage_limit = plan_limits.get('storage_gb', 0)
        if storage_limit < 25:  # E-commerce typically needs more storage
            warnings.append(f"⚠️ Your {plan_name} plan includes only {storage_limit}GB storage. E-commerce sites typically need more for product images.")
            recommendations.append("Consider upgrading to Pro plan (25GB storage) or E-Commerce plan (100GB storage)")
        
        # Check bandwidth (e-commerce sites get more traffic)
        bandwidth_limit = plan_limits.get('bandwidth_gb', 0)
        if bandwidth_limit < 50:
            warnings.append(f"⚠️ Your {plan_name} plan includes only {bandwidth_limit}GB bandwidth. Online stores often exceed this with customer traffic.")
            recommendations.append("Higher plans include more bandwidth for busy online stores")
        
        # Check API calls (payment processing, inventory management)
        api_limit = plan_limits.get('api_calls_monthly', 0)
        if api_limit < 10000:
            warnings.append(f"⚠️ Your {plan_name} plan includes only {api_limit} API calls/month. E-commerce features use APIs for payments and inventory.")
            recommendations.append("Pro plan (10,000 API calls) or E-Commerce plan (100,000 API calls) recommended for online stores")
        
        return {
            'warnings': warnings,
            'recommendations': recommendations,
            'ecommerce_analysis': {
                'storage_sufficient': storage_limit >= 25,
                'bandwidth_sufficient': bandwidth_limit >= 50,
                'api_calls_sufficient': api_limit >= 10000,
                'overall_recommendation': 'upgrade_recommended' if len(warnings) > 1 else 'current_plan_ok'
            }
        }
    
    @staticmethod
    def _analyze_usage_compatibility(user, feature):
        """Analyze usage implications for recurring features"""
        # This would analyze things like email marketing limits, storage usage, etc.
        return {
            'usage_analysis': {
                'estimated_monthly_usage': 'varies',
                'overage_risk': 'low',
            }
        }
    
    @staticmethod
    def _get_upgrade_recommendations(user, feature):
        """Get plan upgrade recommendations based on feature selection"""
        subscription = user.subscriptions.filter(is_active=True).first()
        current_plan = subscription.subscription_plan if subscription else 'No Plan'
        
        recommendations = []
        
        # If user wants e-commerce features but has Starter plan
        if (feature.category and feature.category.name == 'E-Commerce' and 
            current_plan == 'Starter'):
            
            recommendations.append({
                'plan': 'E-Commerce',
                'monthly_cost': 49.00,
                'benefits': [
                    '25 projects (vs 1 in Starter)',
                    '100GB storage (vs 5GB)',
                    '200GB bandwidth (vs 10GB)',
                    '100,000 API calls (vs 1,000)',
                    '10,000 emails/month (vs 100)',
                    '10 custom domains (vs 0)',
                    'All e-commerce features included'
                ],
                'savings': f"E-Commerce plan includes most e-commerce features at no extra cost",
                'recommendation_reason': "Designed specifically for online stores"
            })
            
            recommendations.append({
                'plan': 'Pro',
                'monthly_cost': 19.00,
                'benefits': [
                    '5 projects (vs 1 in Starter)',
                    '25GB storage (vs 5GB)',
                    '50GB bandwidth (vs 10GB)',
                    '10,000 API calls (vs 1,000)',
                    '1,000 emails/month (vs 100)',
                    '3 custom domains (vs 0)'
                ],
                'savings': f"Better limits for growing businesses",
                'recommendation_reason': "Good middle ground with better limits"
            })
        
        return recommendations
    
    @staticmethod
    def create_pricing_explanation(user, selected_features):
        """
        Create a comprehensive pricing explanation for multiple features
        Perfect for checkout pages or feature selection
        """
        if not selected_features:
            return {'error': 'No features selected'}
        
        explanation = {
            'user_plan': 'No Plan',
            'selected_features': [],
            'cost_summary': {
                'one_time_total': Decimal('0'),
                'monthly_total': Decimal('0'),
                'included_features': 0,
                'paid_features': 0
            },
            'recommendations': [],
            'warnings': [],
            'plan_comparison': {}
        }
        
        subscription = user.subscriptions.filter(is_active=True).first()
        if subscription:
            explanation['user_plan'] = subscription.subscription_plan
        
        # Analyze each feature
        for feature_slug in selected_features:
            feature_analysis = PricingCalculatorService.calculate_feature_cost_for_user(
                user, feature_slug, explain=True
            )
            
            if 'error' not in feature_analysis:
                explanation['selected_features'].append(feature_analysis)
                
                # Add to cost summary
                if feature_analysis['feature']['pricing_type'] == 'one-time':
                    explanation['cost_summary']['one_time_total'] += feature_analysis['total_cost']
                    explanation['cost_summary']['paid_features'] += 1
                elif feature_analysis['feature']['pricing_type'] == 'recurring':
                    explanation['cost_summary']['monthly_total'] += feature_analysis['total_cost']
                    explanation['cost_summary']['paid_features'] += 1
                elif feature_analysis['feature']['pricing_type'] == 'included':
                    explanation['cost_summary']['included_features'] += 1
                
                # Collect warnings and recommendations
                explanation['warnings'].extend(feature_analysis.get('warnings', []))
                explanation['recommendations'].extend(feature_analysis.get('recommendations', []))
        
        # Create plan comparison if e-commerce features are selected
        has_ecommerce = any(
            f['feature']['category'] == 'E-Commerce' 
            for f in explanation['selected_features']
        )
        
        if has_ecommerce and explanation['user_plan'] in ['Starter', 'Pro']:
            explanation['plan_comparison'] = PricingCalculatorService._create_plan_comparison(
                explanation['user_plan'], explanation['cost_summary']
            )
        
        return explanation
    
    @staticmethod
    def _create_plan_comparison(current_plan, cost_summary):
        """Create a comparison showing cost with current plan vs upgrading"""
        plan_prices = {
            'Starter': 9.00,
            'Pro': 19.00,
            'E-Commerce': 49.00
        }
        
        current_monthly = plan_prices.get(current_plan, 0)
        
        # Calculate total monthly cost with current plan
        current_plan_total = (
            current_monthly + 
            float(cost_summary['monthly_total'])
        )
        
        # Calculate one-time cost (always applies regardless of plan)
        one_time_cost = float(cost_summary['one_time_total'])
        
        comparison = {
            'current_plan': {
                'name': current_plan,
                'monthly_cost': current_monthly,
                'feature_costs': float(cost_summary['monthly_total']),
                'total_monthly': current_plan_total,
                'one_time_cost': one_time_cost,
                'first_month_total': current_plan_total + one_time_cost
            },
            'recommended_plan': {
                'name': 'E-Commerce',
                'monthly_cost': plan_prices['E-Commerce'],
                'feature_costs': 0,  # Most e-commerce features included
                'total_monthly': plan_prices['E-Commerce'],
                'one_time_cost': one_time_cost * 0.5,  # Assume 50% discount on features
                'first_month_total': plan_prices['E-Commerce'] + (one_time_cost * 0.5),
                'savings_monthly': current_plan_total - plan_prices['E-Commerce'],
                'savings_first_month': (current_plan_total + one_time_cost) - (plan_prices['E-Commerce'] + one_time_cost * 0.5)
            }
        }
        
        comparison['recommendation'] = (
            "upgrade" if comparison['recommended_plan']['savings_monthly'] > 0 
            else "current_plan"
        )
        
        return comparison


class UserFriendlyPricingService:
    """Service to make pricing more understandable with clear explanations"""
    
    @staticmethod
    def explain_billing_scenario(user, feature_selections):
        """
        Explain exactly what the user will be charged and when
        Perfect for showing before checkout
        """
        explanation = PricingCalculatorService.create_pricing_explanation(user, feature_selections)
        
        if 'error' in explanation:
            return explanation
        
        # Create user-friendly billing explanation
        billing_explanation = {
            'today_charges': [],
            'monthly_charges': [],
            'what_happens_next': [],
            'total_today': Decimal('0'),
            'total_monthly': Decimal('0'),
            'plain_english': []
        }
        
        # Process one-time charges
        if explanation['cost_summary']['one_time_total'] > 0:
            billing_explanation['today_charges'].append({
                'description': 'Feature setup fees',
                'amount': float(explanation['cost_summary']['one_time_total']),
                'details': 'One-time payment for permanent features'
            })
            billing_explanation['total_today'] += explanation['cost_summary']['one_time_total']
            billing_explanation['plain_english'].append(
                f"You'll pay ${explanation['cost_summary']['one_time_total']} today for feature setup. "
                "This is a one-time payment - you own these features forever."
            )
        
        # Process monthly charges
        if explanation['cost_summary']['monthly_total'] > 0:
            billing_explanation['monthly_charges'].append({
                'description': 'Recurring feature costs',
                'amount': float(explanation['cost_summary']['monthly_total']),
                'details': 'Monthly charges for ongoing features'
            })
            billing_explanation['total_monthly'] += explanation['cost_summary']['monthly_total']
            billing_explanation['plain_english'].append(
                f"Starting next month, you'll pay an additional ${explanation['cost_summary']['monthly_total']}/month "
                "for recurring features. You can cancel these anytime."
            )
        
        # Add plan cost
        subscription = user.subscriptions.filter(is_active=True).first()
        if subscription:
            plan_prices = {'Starter': 9.00, 'Pro': 19.00, 'E-Commerce': 49.00}
            plan_cost = plan_prices.get(subscription.subscription_plan, 0)
            
            billing_explanation['monthly_charges'].append({
                'description': f'{subscription.subscription_plan} plan',
                'amount': plan_cost,
                'details': 'Your current subscription plan'
            })
            billing_explanation['total_monthly'] += Decimal(str(plan_cost))
        
        # Add what happens next
        if billing_explanation['total_today'] > 0:
            billing_explanation['what_happens_next'].append(
                f"Your card will be charged ${billing_explanation['total_today']} today"
            )
        
        if billing_explanation['total_monthly'] > 0:
            billing_explanation['what_happens_next'].append(
                f"Starting next month, your monthly bill will be ${billing_explanation['total_monthly']}"
            )
        
        billing_explanation['what_happens_next'].extend([
            "Features will be activated within 24 hours",
            "You can manage all features from your dashboard",
            "Cancel recurring features anytime with no penalties"
        ])
        
        return {
            'billing_explanation': billing_explanation,
            'detailed_breakdown': explanation,
            'user_friendly': True
        }
