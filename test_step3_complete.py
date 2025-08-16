#!/usr/bin/env python3

import os
import sys
import django
import json

# Add the project directory to the Python path
sys.path.insert(0, '/Users/ruslansnet/Coding/devdmv.com')

# Set Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'conf.settings')

# Setup Django
django.setup()

from devdmv.forms import Step3Form
from devdmv.models import ProjectFeature, Project, User

def test_step3_complete():
    print("Testing complete Step 3 form data...")
    
    # Get sample features
    included_features = ProjectFeature.objects.filter(price=0)[:3]
    paid_features = ProjectFeature.objects.filter(price__gt=0)[:2]
    
    print(f"Found {included_features.count()} included features")
    print(f"Found {paid_features.count()} paid features")
    
    # Create test feature data that mimics frontend structure
    selected_features = []
    
    # Add included features (like the frontend initialization)
    for feature in included_features:
        selected_features.append({
            'uuid': str(feature.uuid),
            'name': feature.name,
            'price': float(feature.price),
            'pricing_type': feature.pricing_type,
            'slug': feature.slug
        })
    
    # Add some paid features (like user selection)
    for feature in paid_features:
        selected_features.append({
            'uuid': str(feature.uuid),
            'name': feature.name,
            'price': float(feature.price),
            'pricing_type': feature.pricing_type,
            'slug': feature.slug
        })
    
    # Test data that simulates what the frontend sends
    form_data = {
        'selected_features': selected_features
    }
    
    print(f"\nTesting with {len(selected_features)} features:")
    for feature in selected_features:
        print(f"  - {feature['name']} (${feature['price']}, {feature['pricing_type']})")
    
    # Test form validation
    form = Step3Form(form_data)
    if form.is_valid():
        print("\n✅ Step3Form validation PASSED")
        print("All features have required fields: uuid, name, price, pricing_type")
        return True
    else:
        print("\n❌ Step3Form validation FAILED")
        print(f"Errors: {form.errors}")
        return False

def test_step3_json_structure():
    print("\n" + "="*50)
    print("Testing JSON structure that matches frontend...")
    
    # Test data structure that exactly matches what frontend should send
    frontend_data = {
        "features": {
            "selected_features": [
                {
                    "uuid": "4d278eeb-b1bd-4f19-b967-ea42171fa473",
                    "name": "Mobile-Friendly Design",
                    "price": 0,
                    "pricing_type": "included",
                    "slug": "mobile-friendly-design"
                }
            ]
        },
        "pages": {
            "selected_pages": [
                {
                    "id": "home",
                    "name": "Home Page",
                    "category": "Essential",
                    "is_required": True
                },
                {
                    "id": "about",
                    "name": "About Us",
                    "category": "Essential",
                    "is_required": True
                },
                {
                    "id": "contact",
                    "name": "Contact",
                    "category": "Essential",
                    "is_required": True
                }
            ]
        },
        "payment": {
            "total_one_time_cost": 0,
            "total_recurring_cost": 9,
            "payment_type": "recurring"
        }
    }
    
    print("Frontend JSON structure:")
    print(json.dumps(frontend_data, indent=2))
    
    # Extract just the features for form validation
    features_for_form = frontend_data["features"]["selected_features"]
    form_data = {'selected_features': features_for_form}
    
    form = Step3Form(form_data)
    if form.is_valid():
        print("\n✅ Form validation PASSED for frontend structure")
        return True
    else:
        print("\n❌ Form validation FAILED for frontend structure")
        print(f"Errors: {form.errors}")
        return False

if __name__ == '__main__':
    success1 = test_step3_complete()
    success2 = test_step3_json_structure()
    
    if success1 and success2:
        print("\n🎉 All tests PASSED! The form should work correctly now.")
    else:
        print("\n💥 Some tests FAILED. Check the errors above.")
