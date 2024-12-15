from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from ...models import User, ProjectFeature

class Command(BaseCommand):
    help = 'Creates new groups'

    def handle(self, *args, **options): 
        features = [
            {"General Features": {
                "price": 250.00,
                "category": "General",
                "order": 1,
                "features": {
                    "SEO Optimization": "Enhance website visibility in search engines.",
                    "Content Management System (CMS)": "User-friendly interface for managing website content.",
                    "Responsive Design": "Ensure the website is mobile-friendly and adapts to various devices.",
                    "Social Media Integration": "Connect website to social media platforms for sharing and engagement.",
                    "Analytics and Tracking": "Integrate Google Analytics or similar tools to track user behavior.",
                    "Custom Domain Setup": "Assistance with domain registration and configuration.",
                    "SSL Certificate Installation": "Secure the website with HTTPS.",
                    "User-Friendly Dashboard": "Easy-to-navigate dashboard for managing website settings."
                }
            }},
            {"E-commerce Features": {
                "price": 500.00,
                "category": "E-commerce",
                "order": 2,
                "features": {
                    "E-commerce Functionality": "Set up an online store, including product listings and payment gateways.",
                    "Shopping Cart Integration": "Enable customers to add multiple items and checkout easily.",
                    "Inventory Management": "Manage product stock levels.",
                    "Discount and Coupon Management": "Create promotional codes for sales.",
                    "Simple Payment Options": "Integrate payment options like PayPal, Stripe, and credit/debit cards."
                }
            }},
            {"Design and Aesthetics": {
                "price": 300.00,
                "category": "Design",
                "order": 3,
                "features": {
                    "Custom Graphic Design": "Unique graphics and logos tailored to the brand.",
                    "Template Customization": "Modify existing templates to fit specific user needs.",
                    "Photo Gallery": "Showcase images with customizable galleries.",
                    "Video Backgrounds": "Use videos as backgrounds for dynamic visuals.",
                    "Color Scheme Customization": "Allow users to pick colors that reflect their brand identity."
                }
            }},
            {"Functional Enhancements": {
                "price": 150.00,
                "category": "Functionality",
                "order": 4,
                "features": {
                    "Newsletter Subscription": "Add a sign-up form for users to join mailing lists.",
                    "Blog Integration": "Enable a blogging platform for content marketing.",
                    "Event Calendar": "Display upcoming events and manage RSVPs.",
                    "Live Chat Support": "Integrate a live chat feature for customer support.",
                    "Contact Form": "Customizable contact forms for user inquiries.",
                    "FAQs Section": "Add frequently asked questions to address common customer concerns."
                }
            }},
            {"Performance and Security": {
                "price": 200.00,
                "category": "Performance & Security",
                "order": 5,
                "features": {
                    "Performance Optimization": "Speed enhancements for faster loading times.",
                    "Backup and Recovery": "Regular backups to protect against data loss.",
                    "Firewall and Security Monitoring": "Protect the website against cyber threats.",
                    "Accessibility Features": "Ensure compliance with accessibility standards.",
                    "Spam Protection": "Integrate tools to prevent spam submissions in forms."
                }
            }},
            {"Custom Functionality": {
                "price": 400.00,
                "category": "Custom Development",
                "order": 6,
                "features": {
                    "API Integrations": "Connect with third-party services and applications.",
                    "Membership Systems": "Create user accounts and membership functionalities.",
                    "User Reviews and Ratings": "Allow customers to leave reviews and feedback.",
                    "Multi-language Support": "Build websites that support multiple languages.",
                    "Custom Widgets": "Unique widgets for displaying content in creative ways.",
                    "Countdown Timers": "Create urgency for sales or events with countdown timers."
                }
            }},
            {"Maintenance and Support": {
                "price": 100.00,
                "category": "Maintenance",
                "order": 7,
                "features": {
                    "Monthly Maintenance Plan": "Ongoing support and updates for the website.",
                    "Training Sessions": "Provide training for users on how to manage their site.",
                    "Consultation Services": "Offer strategic advice on digital marketing and website growth.",
                    "Technical Support": "Access to support for technical issues via chat or email."
                }
            }},
            {"User Engagement Features": {
                "price": 250.00,
                "category": "Engagement",
                "order": 8,
                "features": {
                    "Polls and Surveys": "Collect user feedback through interactive polls and surveys.",
                    "Forum or Community Section": "Build a platform for users to interact and share ideas.",
                    "User Profiles": "Allow users to create and customize their profiles.",
                    "Membership Tiers": "Implement different levels of membership with varying benefits.",
                    "Referral Programs": "Encourage users to refer others in exchange for rewards."
                }
            }},
            {"Advanced E-commerce Features": {
                "price": 600.00,
                "category": "E-commerce",
                "order": 9,
                "features": {
                    "Subscription Products": "Set up recurring billing for subscription-based services.",
                    "Wish Lists": "Allow users to save products for later.",
                    "Product Comparison": "Enable users to compare different products side by side.",
                    "Abandoned Cart Recovery": "Send reminders to users who leave items in their cart.",
                    "Gift Card Integration": "Allow customers to purchase gift cards."
                }
            }},
            {"Marketing and Promotion": {
                "price": 350.00,
                "category": "Marketing",
                "order": 10,
                "features": {
                    "Email Marketing Integration": "Connect with platforms like Mailchimp for email campaigns.",
                    "Landing Page Creation": "Design targeted landing pages for campaigns.",
                    "Affiliate Program Setup": "Allow users to create and manage affiliate programs.",
                    "Promotional Banners": "Custom banners for announcing sales or new products.",
                    "Social Proof Widgets": "Showcase user testimonials or reviews on the homepage."
                }
            }},
            {"Content Features": {
                "price": 200.00,
                "category": "Content",
                "order": 11,
                "features": {
                    "Custom Forms": "Create tailored forms for various purposes (e.g., feedback, inquiries).",
                    "Image/Video Slider": "Dynamic sliders for showcasing content or products.",
                    "FAQ Section": "Build a dedicated area for frequently asked questions.",
                    "Customizable Footer": "Allow users to edit footer content with links, icons, and information.",
                    "Blog Categories": "Organize blog content by categories for easier navigation."
                }
            }},
            {"Technical Enhancements": {
                "price": 300.00,
                "category": "Technical",
                "order": 12,
                "features": {
                    "Content Delivery Network (CDN) Integration": "Improve loading speed by using a CDN.",
                    "Progressive Web App (PWA) Capabilities": "Turn websites into PWAs for better mobile experiences.",
                    "Schema Markup": "Implement structured data for improved SEO.",
                    "Automated Testing Tools": "Offer tools for monitoring website performance and errors.",
                    "Version Control for Content": "Track changes made to the website's content."
                }
            }},
            {"Social Proof Features": {
                "price": 150.00,
                "category": "Social Proof",
                "order": 13,
                "features": {
                    "Testimonials Section": "Display client testimonials for credibility.",
                    "Case Studies": "Showcase detailed success stories or project outcomes.",
                    "Press Mentions": "Display any media coverage or press mentions."
                }
            }},
            {"Personalization and Customization": {
                "price": 250.00,
                "category": "Personalization",
                "order": 14,
                "features": {
                    "Dynamic Content Personalization": "Display personalized content based on user behavior.",
                    "Customizable Checkout Pages": "Tailor checkout experiences to improve conversions.",
                    "Behavior-Based Recommendations": "Show related products based on user interactions."
                }
            }},
            {"Reporting and Analysis": {
                "price": 200.00,
                "category": "Analytics",
                "order": 15,
                "features": {
                    "Custom Reports": "Generate reports on user behavior, sales, or other metrics.",
                    "Heatmaps and User Session Recordings": "Analyze how users interact with the site.",
                    "Sales Analytics": "Provide insights into sales performance and trends."
                }
            }},
            {"Security and Compliance": {
                "price": 250.00,
                "category": "Security",
                "order": 16,
                "features": {
                    "GDPR Compliance Tools": "Help users meet legal requirements for data protection.",
                    "Multi-factor Authentication (MFA)": "Enhance security with additional authentication steps.",
                    "Data Encryption": "Encrypt sensitive user data for additional security."
                }
            }},
            {"Additional Features": {
                "price": 100.00,
                "category": "Additional",
                "order": 17,
                "features": {
                    "Image Optimization": "Automatically compress and optimize images for faster loading.",
                    "Custom 404 Pages": "Create unique 404 error pages to guide users back.",
                    "Live Streaming Capabilities": "Enable live video streaming for events or presentations.",
                    "Chatbot Integration": "Use AI chatbots for customer support and engagement.",
                    "Membership-Only Content": "Restrict certain content to members only.",
                    "Testimonials Carousel": "A rotating display of customer testimonials."
                }
            }},
            {"User Experience Improvements": {
                "price": 200.00,
                "category": "User Experience",
                "order": 18,
                "features": {
                    "Improved Navigation Menus": "Create user-friendly menus for better site navigation.",
                    "Breadcrumb Navigation": "Help users keep track of their location on the site.",
                    "One-Click Checkout": "Streamline the purchasing process for customers.",
                    "Scroll Animations": "Enhance user engagement with animated elements."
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
