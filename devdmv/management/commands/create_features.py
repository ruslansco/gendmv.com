from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from ...models import User, ProjectFeature

class Command(BaseCommand):
    help = 'Creates new groups'

    def handle(self, *args, **options): 
        features = [
            {"Free Features": {
                "price": 0.00,
                "category": "Free",
                "order": 1,
                "description": "Basic features to get started with a professional and functional website.",
                "features": {
                    "Custom Domain": "Registering and connecting a custom domain.",
                    "Responsive Website Design": "Ensure your site looks great on all devices.",
                    "Social Media Links": "Basic integration of social media links for sharing.",
                    "SSL Certificate Setup": "Enable secure HTTPS connections for your site.",
                    "SEO Checklist": "Basic guidelines to improve search engine rankings.",
                    "Google Analytics Setup": "Easy integration for tracking site traffic."
                }
            }},
            {"General Features": {
                "price": 250.00,
                "category": "General",
                "order": 2,
                "description": "Essential features to build a solid foundation for your online presence.",
                "features": {
                    "SEO Optimization": "Improve rankings, drive organic traffic, and increase conversions.",
                    "Content Management System (CMS)": "User-friendly tools for creating and managing website content efficiently.",
                    "Responsive Design": "Reach users on any device with a seamless, mobile-friendly experience.",
                    "Social Media Integration": "Connect and engage through built-in social media sharing options.",
                    "Analytics and Tracking": "Track user behavior and performance metrics with tools like Google Analytics.",
                    "Custom Domain Setup": "Assistance with choosing, registering, and configuring your domain.",
                    "SSL Certificate Installation": "Protect your users' data and enhance trust with HTTPS encryption.",
                    "User-Friendly Dashboard": "Easily manage all website settings from an intuitive interface."
                }
            }},
            {"E-commerce Essentials": {
                "price": 500.00,
                "category": "E-commerce",
                "order": 3,
                "description": "Tools to create a powerful online store and drive sales.",
                "features": {
                    "Secure Payment Gateways": "Seamlessly integrate Stripe, PayPal, or credit cards.",
                    "Product Management System": "Add, update, and manage your products.",
                    "Coupon and Discount Tools": "Create promotional codes and discounts.",
                    "Shopping Cart Integration": "Provide a streamlined checkout experience with a robust shopping cart system.",
                    "Abandoned Cart Recovery": "Automatically remind customers to complete purchases."
                }
            }},
            {"Design and Branding": {
                "price": 300.00,
                "category": "Design",
                "order": 4,
                "description": "Bring your brand to life with stunning visual designs.",
                "features": {
                    "Custom Logo Creation": "Design a professional logo that resonates with your brand.",
                    "Photo and Video Galleries": "Visually showcase your products or services.",
                    "Template Customization": "Modify templates to perfectly align with your brand.",
                    "Brand Color Palette Tool": "Choose colors that match your brand personality."
                }
            }},
            {"Performance and Security": {
                "price": 250.00,
                "category": "Performance & Security",
                "order": 5,
                "description": "Boost performance and safeguard your website against potential threats.",
                "features": {
                    "Page Speed Optimization": "Reduce load times for better performance.",
                    "Daily Backups": "Protect your data with automatic daily backups.",
                    "Accessibility Tools": "Ensure your website is accessible to everyone.",
                    "Firewall and Malware Protection": "Safeguard your site against online threats."
                }
            }},
            {"Advanced Marketing Tools": {
                "price": 400.00,
                "category": "Marketing",
                "order": 6,
                "description": "Drive traffic and conversions with advanced marketing tools.",
                "features": {
                    "Email Campaign Management": "Integrate with platforms like Mailchimp.",
                    "Landing Page Builder": "Create high-converting landing pages.",
                    "Affiliate Program Features": "Set up and manage affiliate marketing campaigns.",
                    "Social Proof Notifications": "Display real-time actions like purchases to build trust."
                }
            }},
            {"Custom Features": {
                "price": 400.00,
                "category": "Custom Development",
                "order": 7,
                "description": "Tailor-made features to meet your unique business needs.",
                "features": {
                    "API Integrations": "Seamlessly connect with third-party services.",
                    "Membership Areas": "Offer exclusive content to subscribers.",
                    "Multi-language Support": "Cater to global audiences with localized content.",
                    "Custom Widgets": "Add unique widgets for personalized user experiences."
                }
            }},
            {"User Engagement Enhancements": {
                "price": 250.00,
                "category": "Engagement",
                "order": 8,
                "description": "Engage users with interactive and community-driven features.",
                "features": {
                    "Interactive Polls and Surveys": "Gather user feedback easily.",
                    "Forum Integration": "Enable discussions and user interactions.",
                    "Gamification Elements": "Introduce rewards or badges to encourage engagement.",
                    "Referral Rewards": "Implement referral programs with incentives."
                }
            }},
            {"Mobile and Progressive Web Apps": {
                "price": 350.00,
                "category": "Mobile",
                "order": 10,
                "description": "Optimize for mobile and deliver app-like experiences.",
                "features": {
                    "Mobile-First Design": "Ensure seamless mobile navigation and layouts.",
                    "Progressive Web App (PWA)": "Turn your site into a fast, app-like experience."
                }
            }},
            {"Ongoing Maintenance and Support": {
                "price": 100.00,
                "category": "Maintenance",
                "order": 11,
                "description": "Continuous support to keep your site secure and up-to-date.",
                "features": {
                    "Monthly Site Updates": "Keep your site up-to-date and secure.",
                    "Dedicated Support": "Access live chat and email support anytime.",
                    "Training for Users": "Tutorials and guides for managing your website."
                }
            }}
        ]

        for feature_category in features:
            for category_name, details in feature_category.items():
                price = details.get("price")
                category = category_name
                order = details.get("order")
                features = details.get("features")

                for feature_name, description in features.items():
                    project_feature, created = ProjectFeature.objects.update_or_create(
                    name=feature_name,
                    defaults={
                        'description': description,
                        'price': price,
                        'category': category,
                        'order': order,
                        'is_active': True,  # Set active by default
                        'is_enabled': True,
                    }
                    )
                    if created:
                        self.stdout.write(self.style.SUCCESS(f'Feature "{feature_name}" created successfully.'))
                    else:
                        self.stdout.write(self.style.SUCCESS(f'Feature "{feature_name}" already exists.'))
