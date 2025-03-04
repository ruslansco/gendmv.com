from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from ...models import User, ProjectFeature

class Command(BaseCommand):
    help = 'Creates new groups'

    def handle(self, *args, **options): 
        features = [
                # Free Features
                {
                    "Free features": {
                        "price": 0.00,
                        "category": "Free",
                        "order": 1,
                        "description": "Perfect for individuals and small projects looking for a simple online presence.",
                        "features": {
                            "Responsive Theme": "Ensure optimal display and functionality across devices.",
                            "Social Media Links": "Basic integration to connect your profiles.",
                            "SSL Certificate Setup": "Secure your website with HTTPS encryption.",
                            "SEO Checklist": "A beginner’s guide to improving search rankings.",
                            "Google Analytics Setup": "Monitor website traffic with ease.",
                            "Basic Contact Form": "Allow visitors to reach you effortlessly."
                        }
                    }
                },
                # General Features
                {
                    "General Features": {
                        "price": 250.00,
                        "category": "General",
                        "order": 2,
                        "description": "Everything you need to build a professional, functional website.",
                        "features": {
                            "SEO Optimization": "Boost visibility and drive organic traffic.",
                            "Content Management System (CMS)": "Easily update your site with a user-friendly editor.",
                            "Advanced Responsive Design": "Optimized performance on all devices.",
                            "Social Media Integration": "Seamless sharing and engagement across platforms.",
                            "Analytics & Tracking": "Gain deep insights into visitor behavior.",
                            "Custom Domain Setup": "Get personalized help in setting up your domain.",
                            "SSL Certificate Installation": "Secure data with HTTPS encryption.",
                            "User-Friendly Dashboard": "Manage your entire site effortlessly.",
                            "Google Maps Integration": "Showcase your location with embedded maps."
                        }
                    }
                },
                # E-Commerce Essentials
                {
                    "E-Commerce Essentials": {
                        "price": 500.00,
                        "category": "E-Commerce",
                        "order": 3,
                        "description": "Set up a professional online store and start selling in no time.",
                        "features": {
                            "Secure Payment Gateways": "Accept payments via PayPal, Stripe, and more.",
                            "Product Management System": "Easily add, edit, and organize products.",
                            "Coupons & Discounts": "Attract more customers with promotions.",
                            "Shopping Cart Integration": "Ensure a smooth checkout experience.",
                            "Abandoned Cart Recovery": "Re-engage lost customers with automated follow-ups.",
                            "Inventory Management": "Keep track of stock levels and availability."
                        }
                    }
                },
                # Design & Branding
                {
                    "Design & Branding": {
                        "price": 300.00,
                        "category": "Design",
                        "order": 4,
                        "description": "Enhance your brand with a polished, professional look.",
                        "features": {
                            "Custom Logo Creation": "Get a tailored logo for your brand.",
                            "Photo & Video Galleries": "Showcase your visuals beautifully.",
                            "Template Customization": "Adjust layouts, colors, and fonts.",
                            "Brand Color Palette Tool": "Maintain a cohesive brand identity.",
                            "Typography Selection": "Choose fonts that match your brand’s personality."
                        }
                    }
                },
                # Performance & Security
                {
                    "Performance & Security": {
                        "price": 250.00,
                        "category": "Performance",
                        "order": 5,
                        "description": "Optimize speed, reliability, and security to keep your website running smoothly.",
                        "features": {
                            "Page Speed Optimization": "Faster load times for better user experience.",
                            "Daily Backups": "Secure automatic backups for data protection.",
                            "Accessibility Tools": "Make your site compliant with accessibility standards.",
                            "Firewall & Malware Protection": "Advanced security against cyber threats.",
                            "Uptime Monitoring": "Ensure your website remains online 24/7."
                        }
                    }
                },
                # Advanced Marketing Tools
                {
                    "Advanced Marketing Tools": {
                        "price": 400.00,
                        "category": "Marketing",
                        "order": 6,
                        "description": "Take your marketing to the next level and grow your audience.",
                        "features": {
                            "Email Campaign Management": "Send targeted emails via Mailchimp.",
                            "Landing Page Builder": "Design high-converting landing pages.",
                            "Affiliate Program Features": "Build and manage an affiliate program.",
                            "Social Proof Notifications": "Display real-time customer actions for credibility.",
                            "Retargeting Ads Setup": "Reconnect with previous visitors."
                        }
                    }
                },
                # Custom Development
                {
                    "Custom Development": {
                        "price": 400.00,
                        "category": "Development",
                        "order": 7,
                        "description": "Unique solutions tailored to your business needs.",
                        "features": {
                            "API Integrations": "Seamlessly connect with third-party services.",
                            "Membership Areas": "Offer exclusive content for registered users.",
                            "Multi-language Support": "Cater to a global audience.",
                            "Custom Widgets": "Add personalized and interactive site elements.",
                            "Dynamic Forms": "Create customized forms to capture specific data."
                        }
                    }
                },
                # User Engagement Enhancements
                {
                    "User Engagement Enhancements": {
                        "price": 250.00,
                        "category": "Engagement",
                        "order": 8,
                        "description": "Boost visitor interaction and engagement on your site.",
                        "features": {
                            "Interactive Polls & Surveys": "Gather valuable customer feedback.",
                            "Forum Integration": "Create a space for community discussions.",
                            "Gamification Elements": "Add rewards, points, and badges.",
                            "Referral Rewards": "Encourage word-of-mouth marketing.",
                            "Live Chat Integration": "Offer real-time support to customers."
                        }
                    }
                },
                # Mobile & Progressive Web Apps
                {
                    "Mobile & Progressive Web Apps": {
                        "price": 350.00,
                        "category": "Mobile",
                        "order": 9,
                        "description": "Deliver an app-like experience on mobile devices.",
                        "features": {
                            "Mobile-First Design": "Ensure seamless usability on smartphones.",
                            "Progressive Web App (PWA)": "Enable offline functionality & push notifications.",
                            "Push Notifications": "Send timely alerts and updates."
                        }
                    }
                },
                # Ongoing Maintenance & Support
                {
                    "Ongoing Maintenance & Support": {
                        "price": 100.00,
                        "category": "Maintenance",
                        "order": 10,
                        "description": "Keep your website secure, updated, and running smoothly.",
                        "features": {
                            "Monthly Site Updates": "Ensure security and performance improvements.",
                            "Dedicated Support": "Get priority assistance when needed.",
                            "User Training": "Learn how to manage and optimize your site.",
                            "Security Audits": "Regular checkups to prevent vulnerabilities."
                        }
                    }
                }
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
