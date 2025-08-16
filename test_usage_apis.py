#!/usr/bin/env python
"""
Test script for the new usage tracking APIs
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'conf.settings')
django.setup()

from django.contrib.auth import get_user_model
from devdmv.models import Project, ProjectFeature, UserSubscription, PlanLimit, FeatureUsage
from devdmv.business_services import UsageTrackingService, SubscriptionBillingService, PlanUpgradeService
from decimal import Decimal
import json

User = get_user_model()

def test_usage_tracking():
    """Test the usage tracking functionality"""
    print("🧪 Testing Usage Tracking System")
    print("=" * 50)
    
    # Get or create a test user
    user, created = User.objects.get_or_create(
        email='test@example.com',
        defaults={
            'username': 'testuser',
            'first_name': 'Test',
            'last_name': 'User'
        }
    )
    
    if created:
        print(f"✅ Created test user: {user.email}")
    else:
        print(f"📋 Using existing test user: {user.email}")
    
    # Create or get a test subscription
    subscription, created = UserSubscription.objects.get_or_create(
        user=user,
        defaults={
            'subscription_plan': 'Pro',
            'stripe_subscription_id': 'sub_test_123',
            'is_active': True,
            'base_price': Decimal('49.99'),
            'features_and_upgrades': {}
        }
    )
    
    if created:
        print(f"✅ Created test subscription: {subscription.subscription_plan}")
    else:
        print(f"📋 Using existing subscription: {subscription.subscription_plan}")
    
    # Create or get a test project
    project, created = Project.objects.get_or_create(
        owner=user,
        project_name='Test Project',
        defaults={
            'description': 'Test project for API testing',
            'project_type_id': 1  # Professional Resume
        }
    )
    
    if created:
        print(f"✅ Created test project: {project.project_name}")
    else:
        print(f"📋 Using existing project: {project.project_name}")
    
    # Test usage recording
    print("\n🔍 Testing Usage Recording...")
    
    # Get a feature to test with
    feature = ProjectFeature.objects.filter(slug='email-marketing').first()
    if not feature:
        print("❌ No email-marketing feature found")
        return
    
    print(f"📧 Testing with feature: {feature.name}")
    
    # Record some usage
    try:
        usage = UsageTrackingService.record_usage(
            user=user,
            project=project,
            feature_slug=feature.slug,
            usage_type='email_sends',
            quantity=50,
            metadata={'campaign': 'test_campaign'}
        )
        print(f"✅ Recorded usage: {usage.quantity} email sends, cost: ${usage.total_cost}")
    except Exception as e:
        print(f"❌ Failed to record usage: {e}")
        return
    
    # Test usage limits checking
    print("\n🚦 Testing Usage Limits...")
    try:
        limit_check = UsageTrackingService.check_usage_limits(
            user=user,
            feature_slug=feature.slug,
            usage_type='email_sends',
            additional_quantity=100
        )
        print(f"📊 Limit check result: {limit_check}")
    except Exception as e:
        print(f"❌ Failed to check limits: {e}")
    
    # Test monthly usage summary
    print("\n📈 Testing Monthly Usage Summary...")
    try:
        usage_summary = UsageTrackingService.get_monthly_usage(
            user=user,
            feature_slug=feature.slug,
            usage_type='email_sends'
        )
        print(f"📊 Monthly usage: {usage_summary}")
    except Exception as e:
        print(f"❌ Failed to get usage summary: {e}")
    
    # Test billing calculation
    print("\n💰 Testing Billing Calculation...")
    try:
        bill_info = SubscriptionBillingService.calculate_monthly_bill(user)
        if bill_info:
            print(f"💳 Monthly bill: ${bill_info['total']}")
            print(f"   Base cost: ${bill_info['base_cost']}")
            print(f"   Usage charges: ${bill_info['usage_charges']}")
            print(f"   Overage charges: ${bill_info['overage_charges']}")
        else:
            print("📋 No billing info calculated (no active subscription)")
    except Exception as e:
        print(f"❌ Failed to calculate bill: {e}")
    
    # Test plan limits
    print("\n📋 Testing Plan Limits...")
    try:
        plan_limit = PlanLimit.objects.filter(
            plan_name=subscription.subscription_plan,
            feature=feature
        ).first()
        
        if plan_limit:
            print(f"🎯 Plan limit for {feature.name}:")
            print(f"   Included: {plan_limit.is_included}")
            print(f"   Monthly limit: {plan_limit.monthly_limit}")
            print(f"   Overage cost: ${plan_limit.overage_cost_per_unit}")
        else:
            print(f"❌ No plan limit found for {feature.name}")
    except Exception as e:
        print(f"❌ Failed to check plan limits: {e}")
    
    print("\n🎉 Usage tracking test completed!")
    print("=" * 50)

if __name__ == '__main__':
    test_usage_tracking()
