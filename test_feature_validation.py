#!/usr/bin/env python3

import os
import sys
import django

# Add the project directory to the Python path
sys.path.insert(0, '/Users/ruslansnet/Coding/devdmv.com')

# Set Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'conf.settings')

# Setup Django
django.setup()

from devdmv.forms import Step3Form
from devdmv.models import ProjectFeature

def test_feature_validation():
    print("Testing Step3Form validation...")
    
    # Get a sample feature from database
    sample_feature = ProjectFeature.objects.first()
    if not sample_feature:
        print("No features found in database")
        return
    
    print(f"Sample feature: {sample_feature.name} (UUID: {sample_feature.uuid})")
    
    # Test valid feature data structure
    valid_feature_data = {
        'selected_features': [
            {
                'uuid': str(sample_feature.uuid),
                'name': sample_feature.name,
                'price': float(sample_feature.price),
                'pricing_type': sample_feature.pricing_type
            }
        ]
    }
    
    print("\nTesting valid feature data:")
    print(f"Feature data: {valid_feature_data}")
    
    form = Step3Form(valid_feature_data)
    if form.is_valid():
        print("✅ Form validation PASSED")
    else:
        print("❌ Form validation FAILED")
        print(f"Errors: {form.errors}")
    
    # Test invalid feature data (missing name)
    invalid_feature_data = {
        'selected_features': [
            {
                'uuid': str(sample_feature.uuid),
                'price': float(sample_feature.price),
                'pricing_type': sample_feature.pricing_type
                # Missing 'name' field
            }
        ]
    }
    
    print("\nTesting invalid feature data (missing name):")
    print(f"Feature data: {invalid_feature_data}")
    
    form2 = Step3Form(invalid_feature_data)
    if form2.is_valid():
        print("❌ Form validation PASSED (should have failed)")
    else:
        print("✅ Form validation correctly FAILED")
        print(f"Expected errors: {form2.errors}")

if __name__ == '__main__':
    test_feature_validation()
