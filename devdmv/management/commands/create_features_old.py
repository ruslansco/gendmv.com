from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from ...models import User, ProjectFeature

class Command(BaseCommand):
    help = 'Creates new groups'

    def handle(self, *args, **options): 
        [
            # Base Package 1: Starter (Essentials)
            {
                "name": "Starter",
                "price": {"one_time": 99.00, "recurring": 9.00}, # One-time or monthly option
                "category": "Free",
                "order": 1,
                "description": "Launch a basic site with essential features.",
                "features": [
                    {
                        "feature_name": "Mobile-Friendly Design",
                        "feature_description": "Looks great on all devices with a responsive layout.",
                        "feature_price": 0.00,
                        "pricing_type": "included",
                        "feature_order": 1
                    },
                    {
                        "feature_name": "Social Media Links",
                        "feature_description": "Link to your social profiles to grow your audience.",
                        "feature_price": 0.00,
                        "pricing_type": "included",
                        "feature_order": 2
                    },
                    {
                        "feature_name": "SSL Security",
                        "feature_description": "Keep your site secure with free HTTPS encryption.",
                        "feature_price": 0.00,
                        "pricing_type": "included",
                        "feature_order": 3
                    },
                    {
                        "feature_name": "Basic Contact Form",
                        "feature_description": "Let visitors reach you with a simple form.",
                        "feature_price": 0.00,
                        "pricing_type": "included",
                        "feature_order": 4
                    },
                    {
                        "feature_name": "Analytics Starter",
                        "feature_description": "Track visitors with basic Google Analytics.",
                        "feature_price": 0.00,
                        "pricing_type": "included",
                        "feature_order": 5
                    }
                ]
            },

            # Base Package 2: Professional Suite
            {
                "name": "Pro",
                "price": {"one_time": 249.00, "recurring": 19.00},
                "category": "Business",
                "order": 2,
                "description": "Grow your site with tools for traffic and engagement.",
                "features": [
                    {
                        "feature_name": "SEO Boost",
                        "feature_description": "Improve search rankings with keywords and meta tags.",
                        "feature_price": 50.00,
                        "pricing_type": "included",
                        "feature_order": 1
                    },
                    {
                        "feature_name": "Easy CMS",
                        "feature_description": "Update your site effortlessly with a simple editor.",
                        "feature_price": 60.00,
                        "pricing_type": "included",
                        "feature_order": 2
                    },
                    {
                        "feature_name": "Social Sharing",
                        "feature_description": "Add share buttons and feeds to connect with visitors.",
                        "feature_price": 40.00,
                        "pricing_type": "included",
                        "feature_order": 3
                    },
                    {
                        "feature_name": "Analytics Plus",
                        "feature_description": "Get deeper insights with real-time visitor data.",
                        "feature_price": 50.00,
                        "pricing_type": "included",
                        "feature_order": 4
                    }
                ]
            },

            # Base Package 3: E-Commerce Pro
            {
                "name": "E-Commerce",
                "price": {"one_time": 499.00, "recurring": 49.00},
                "category": "E-Commerce",
                "order": 3,
                "description": "Run a powerful online store with core selling tools.",
                "features": [
                    {
                        "feature_name": "Payment Gateways",
                        "feature_description": "Accept payments via Stripe, PayPal, and more.",
                        "feature_price": 100.00,
                        "pricing_type": "included",
                        "feature_order": 1
                    },
                    {
                        "feature_name": "Product Dashboard",
                        "feature_description": "Manage your inventory with an easy-to-use system.",
                        "feature_price": 80.00,
                        "pricing_type": "included",
                        "feature_order": 2
                    },
                    {
                        "feature_name": "Coupons & Discounts",
                        "feature_description": "Offer deals to attract and retain customers.",
                        "feature_price": 80.00,
                        "pricing_type": "included",
                        "feature_order": 3
                    }
                ]
            },

            # Optional Upgrades (Cross-Category)
            {
                "name": "Optional Upgrades",
                "category": "Upgrades",
                "order": 4,
                "description": "Enhance your site with these optional features.",
                "features": [
                    # Design Upgrades (One-Time)
                    {
                        "feature_name": "Custom Logo",
                        "feature_description": "Get a professional logo tailored to your brand.",
                        "feature_price": 100.00,
                        "pricing_type": "one-time",
                        "feature_order": 1,
                        "category": "Design"
                    },
                    {
                        "feature_name": "Brand Kit",
                        "feature_description": "Unify your style with colors, fonts, and layouts.",
                        "feature_price": 80.00,
                        "pricing_type": "one-time",
                        "feature_order": 2,
                        "category": "Design"
                    },
                    {
                        "feature_name": "Portfolio Showcase",
                        "feature_description": "Display your work in stunning galleries.",
                        "feature_price": 70.00,
                        "pricing_type": "one-time",
                        "feature_order": 3,
                        "category": "Design"
                    },
                    {
                        "feature_name": "Animation Effects",
                        "feature_description": "Add subtle animations for a dynamic feel.",
                        "feature_price": 50.00,
                        "pricing_type": "one-time",
                        "feature_order": 4,
                        "category": "Design"
                    },
                    {
                        "feature_name": "Dark Mode",
                        "feature_description": "Add a sleek, modern dark theme option.",
                        "feature_price": 50.00,
                        "pricing_type": "one-time",
                        "feature_order": 5,
                        "category": "Design"
                    },

                    # Performance Upgrades (Recurring)
                    {
                        "feature_name": "Speed Boost",
                        "feature_description": "Load faster with caching and optimization.",
                        "feature_price": 10.00,
                        "pricing_type": "recurring", # Monthly fee
                        "feature_order": 6,
                        "category": "Performance"
                    },
                    {
                        "feature_name": "Firewall Protection",
                        "feature_description": "Block hackers and malware with top-tier security.",
                        "feature_price": 15.00,
                        "pricing_type": "recurring",
                        "feature_order": 7,
                        "category": "Performance"
                    },
                    {
                        "feature_name": "CDN Speed",
                        "feature_description": "Deliver content quickly worldwide.",
                        "feature_price": 10.00,
                        "pricing_type": "recurring",
                        "feature_order": 8,
                        "category": "Performance"
                    },
                    {
                        "feature_name": "Daily Backups",
                        "feature_description": "Protect your data with automatic backups.",
                        "feature_price": 5.00,
                        "pricing_type": "recurring",
                        "feature_order": 9,
                        "category": "Performance"
                    },

                    # Marketing Upgrades (Recurring)
                    {
                        "feature_name": "Email Campaigns",
                        "feature_description": "Send targeted emails to grow your audience.",
                        "feature_price": 10.00,
                        "pricing_type": "recurring",
                        "feature_order": 10,
                        "category": "Marketing"
                    },
                    {
                        "feature_name": "Sales Funnels",
                        "feature_description": "Turn visitors into buyers with guided paths.",
                        "feature_price": 15.00,
                        "pricing_type": "recurring",
                        "feature_order": 11,
                        "category": "Marketing"
                    },
                    {
                        "feature_name": "Retargeting Ads",
                        "feature_description": "Bring back visitors with smart ads.",
                        "feature_price": 15.00,
                        "pricing_type": "recurring",
                        "feature_order": 12,
                        "category": "Marketing"
                    },
                    {
                        "feature_name": "AI Chatbot",
                        "feature_description": "Engage visitors 24/7 with an AI assistant.",
                        "feature_price": 10.00,
                        "pricing_type": "recurring",
                        "feature_order": 13,
                        "category": "Marketing"
                    },

                    # Development Upgrades (One-Time)
                    {
                        "feature_name": "Membership Areas",
                        "feature_description": "Offer exclusive content with user logins.",
                        "feature_price": 120.00,
                        "pricing_type": "one-time",
                        "feature_order": 14,
                        "category": "Development"
                    },
                    {
                        "feature_name": "Smart Forms",
                        "feature_description": "Collect leads with dynamic, multi-step forms.",
                        "feature_price": 100.00,
                        "pricing_type": "one-time",
                        "feature_order": 15,
                        "category": "Development"
                    },
                    {
                        "feature_name": "API Connections",
                        "feature_description": "Link to third-party tools like CRMs or payments.",
                        "feature_price": 120.00,
                        "pricing_type": "one-time",
                        "feature_order": 16,
                        "category": "Development"
                    },
                    {
                        "feature_name": "Live Chat",
                        "feature_description": "Support visitors with real-time chat.",
                        "feature_price": 100.00,
                        "pricing_type": "one-time",
                        "feature_order": 17,
                        "category": "Development"
                    },
                    {
                        "feature_name": "Push Alerts",
                        "feature_description": "Notify users about updates or offers.",
                        "feature_price": 100.00,
                        "pricing_type": "one-time",
                        "feature_order": 18,
                        "category": "Development"
                    },
                    {
                        "feature_name": "Forum Integration",
                        "feature_description": "Foster community with discussion boards.",
                        "feature_price": 200.00,
                        "pricing_type": "one-time",
                        "feature_order": 19,
                        "category": "Development"
                    },

                    # Support Upgrades (Recurring)
                    {
                        "feature_name": "Priority Support",
                        "feature_description": "Get fast, expert help when you need it.",
                        "feature_price": 10.00,
                        "pricing_type": "recurring",
                        "feature_order": 20,
                        "category": "Support"
                    },
                    {
                        "feature_name": "Monthly Updates",
                        "feature_description": "Keep your site secure with regular patches.",
                        "feature_price": 5.00,
                        "pricing_type": "recurring",
                        "feature_order": 21,
                        "category": "Support"
                    },

                    # E-Commerce Upgrades (Mixed)
                    {
                        "feature_name": "Abandoned Cart Recovery",
                        "feature_description": "Recover lost sales with automated emails.",
                        "feature_price": 10.00,
                        "pricing_type": "recurring",
                        "feature_order": 22,
                        "category": "E-Commerce"
                    },
                    {
                        "feature_name": "Subscriptions",
                        "feature_description": "Sell recurring products for steady income.",
                        "feature_price": 100.00,
                        "pricing_type": "one-time",
                        "feature_order": 23,
                        "category": "E-Commerce"
                    },
                    {
                        "feature_name": "Multi-Language",
                        "feature_description": "Reach global audiences with translated pages.",
                        "feature_price": 50.00,
                        "pricing_type": "one-time",
                        "feature_order": 24,
                        "category": "Business"
                    }
                ]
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

"""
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
"""