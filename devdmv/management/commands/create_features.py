from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from ...models import User, ProjectFeature

class Command(BaseCommand):
    help = 'Creates new groups'

    def handle(self, *args, **options): 
        features = [
            # Free Features
            {
                "Free Features": {
                    "price": 0.00,
                    "category": "Free",
                    "order": 1,
                    "description": "Essential features to help you establish a professional and functional online presence for free.",
                    "features": {
                        "Custom Domain": "Guidance on registering and connecting a custom domain.",
                        "Responsive Website Design": "Ensure optimal display and functionality across devices.",
                        "Social Media Links": "Basic integration for sharing and connecting social media accounts.",
                        "SSL Certificate Setup": "Enable secure HTTPS connections for trust and security.",
                        "SEO Checklist": "A starter guide to improve search engine visibility.",
                        "Google Analytics Setup": "Basic integration for monitoring website traffic and insights.",
                        "Basic Contact Form": "Simple form for collecting user inquiries."
                    }
                }
            },
            # General Features
            {
                "General Features": {
                    "price": 250.00,
                    "category": "General",
                    "order": 2,
                    "description": "Core features for building a solid foundation for your website.",
                    "features": {
                        "SEO Optimization": "Boost visibility and improve organic traffic.",
                        "Content Management System (CMS)": "Efficient tools to create and manage content.",
                        "Advanced Responsive Design": "Fully optimized experience across all screen sizes.",
                        "Social Media Integration": "Seamless sharing and interaction with your social platforms.",
                        "Analytics and Tracking": "Detailed insights into user behavior and site performance.",
                        "Custom Domain Setup": "End-to-end assistance with domain configuration.",
                        "SSL Certificate Installation": "Ensure data security with HTTPS encryption.",
                        "User-Friendly Dashboard": "Centralized management for all site settings.",
                        "Google Maps Integration": "Embed maps to highlight locations or directions."
                    }
                }
            },
            # E-commerce Essentials
            {
                "E-commerce Essentials": {
                    "price": 500.00,
                    "category": "E-commerce",
                    "order": 3,
                    "description": "Comprehensive tools to create and manage an online store.",
                    "features": {
                        "Secure Payment Gateways": "Support for PayPal, Stripe, and other payment methods.",
                        "Product Management System": "Organize and manage your product catalog efficiently.",
                        "Coupon and Discount Tools": "Attract customers with promotional codes.",
                        "Shopping Cart Integration": "A seamless checkout experience for users.",
                        "Abandoned Cart Recovery": "Recover lost sales with automated follow-ups.",
                        "Inventory Management": "Keep track of stock levels and product availability."
                    }
                }
            },
            # Design and Branding
            {
                "Design and Branding": {
                    "price": 300.00,
                    "category": "Design",
                    "order": 4,
                    "description": "Enhance your brand identity with customized design solutions.",
                    "features": {
                        "Custom Logo Creation": "Create a logo tailored to your brand's values.",
                        "Photo and Video Galleries": "Showcase visuals to attract and engage your audience.",
                        "Template Customization": "Personalize templates to match your brand's aesthetic.",
                        "Brand Color Palette Tool": "Define and use colors that represent your brand.",
                        "Typography Selection": "Choose fonts that align with your brand identity."
                    }
                }
            },
            # Performance and Security
            {
                "Performance and Security": {
                    "price": 250.00,
                    "category": "Performance & Security",
                    "order": 5,
                    "description": "Ensure top-notch performance and protection for your website.",
                    "features": {
                        "Page Speed Optimization": "Faster load times for improved user experience.",
                        "Daily Backups": "Secure automatic backups to protect data.",
                        "Accessibility Tools": "Comply with accessibility standards to reach a wider audience.",
                        "Firewall and Malware Protection": "Defend against cyber threats with advanced tools.",
                        "Uptime Monitoring": "Ensure your website remains online and functional."
                    }
                }
            },
            # Advanced Marketing Tools
            {
                "Advanced Marketing Tools": {
                    "price": 400.00,
                    "category": "Marketing",
                    "order": 6,
                    "description": "Tools to amplify your marketing efforts and drive growth.",
                    "features": {
                        "Email Campaign Management": "Send targeted emails via platforms like Mailchimp.",
                        "Landing Page Builder": "Design high-converting landing pages with ease.",
                        "Affiliate Program Features": "Build and manage affiliate marketing campaigns.",
                        "Social Proof Notifications": "Showcase real-time actions to inspire trust.",
                        "Retargeting Ads Setup": "Reach out to previous visitors with retargeting campaigns."
                    }
                }
            },
            # Custom Features
            {
                "Custom Features": {
                    "price": 400.00,
                    "category": "Custom Development",
                    "order": 7,
                    "description": "Unique solutions tailored to your business needs.",
                    "features": {
                        "API Integrations": "Seamlessly integrate with external services.",
                        "Membership Areas": "Provide exclusive content to registered members.",
                        "Multi-language Support": "Offer localized content for global users.",
                        "Custom Widgets": "Add interactive and personalized widgets.",
                        "Dynamic Forms": "Create forms tailored to collect specific user inputs."
                    }
                }
            },
            # User Engagement Enhancements
            {
                "User Engagement Enhancements": {
                    "price": 250.00,
                    "category": "Engagement",
                    "order": 8,
                    "description": "Engage and interact with your audience effectively.",
                    "features": {
                        "Interactive Polls and Surveys": "Gather feedback with interactive tools.",
                        "Forum Integration": "Enable community discussions on your site.",
                        "Gamification Elements": "Add features like badges and points for engagement.",
                        "Referral Rewards": "Encourage referrals with rewards programs.",
                        "Live Chat Integration": "Provide real-time support to your users."
                    }
                }
            },
            # Mobile and Progressive Web Apps
            {
                "Mobile and Progressive Web Apps": {
                    "price": 350.00,
                    "category": "Mobile",
                    "order": 9,
                    "description": "Create app-like experiences for your mobile users.",
                    "features": {
                        "Mobile-First Design": "Prioritize design and functionality for mobile users.",
                        "Progressive Web App (PWA)": "Enable app-like features directly in the browser.",
                        "Push Notifications": "Send timely updates and alerts to users."
                    }
                }
            },
            # Ongoing Maintenance and Support
            {
                "Ongoing Maintenance and Support": {
                    "price": 100.00,
                    "category": "Maintenance",
                    "order": 10,
                    "description": "Keep your website secure and up-to-date with continuous support.",
                    "features": {
                        "Monthly Site Updates": "Ensure your website remains current and secure.",
                        "Dedicated Support": "Priority access to troubleshooting and assistance.",
                        "User Training": "Comprehensive tutorials for effective website management.",
                        "Security Audits": "Regular checks to identify and address vulnerabilities."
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
