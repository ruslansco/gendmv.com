from django.core.management.base import BaseCommand
from django.db import transaction
from ...models import ProjectFeature, ProjectFeatureCategory
from decimal import Decimal

class Command(BaseCommand):
    help = 'Populates the database with simplified, user-friendly project features and categories'

    def handle(self, *args, **options):
        # Define simplified feature categories
        categories_data = [
            {"name": "Essential", "description": "Must-have features every website needs - reliable, secure, and always included.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6"><path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75 11.25 15 15 9.75m-3-7.036A11.959 11.959 0 0 1 3.598 6 11.99 11.99 0 0 0 3 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016A11.957 11.957 0 0 1 12 2.714Z" /></svg>', "order": 1, "is_premium": False},
            {"name": "Design", "description": "Make your website look professional and stand out from the competition.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6"><path stroke-linecap="round" stroke-linejoin="round" d="M9.53 16.122a3 3 0 0 0-5.78 1.128 2.25 2.25 0 0 1-2.4 2.245 4.5 4.5 0 0 0 8.4-2.245c0-.399-.078-.78-.22-1.128Zm0 0a15.998 15.998 0 0 0 3.388-1.62m-5.043-.025a15.994 15.994 0 0 0 1.622-3.395m3.42 3.42a15.995 15.995 0 0 0 4.764-4.648l3.876-5.814a1.151 1.151 0 0 0-1.597-1.597L14.146 6.32a15.996 15.996 0 0 0-4.649 4.763m3.42 3.42a6.776 6.776 0 0 0-3.42-3.42" /></svg>', "order": 2, "is_premium": True},
            {"name": "Marketing", "description": "Grow your audience and turn visitors into customers with smart marketing tools.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6"><path stroke-linecap="round" stroke-linejoin="round" d="M10.34 15.84c-.688-.06-1.386-.09-2.09-.09H7.5a4.5 4.5 0 1 1 0-9h.75c.704 0 1.402-.03 2.09-.09m0 9.18c.253.962.584 1.892.985 2.783.247.55.06 1.21-.463 1.511l-.657.38c-.551.318-1.26.117-1.527-.461a20.845 20.845 0 0 1-1.44-4.282m3.102.069a18.03 18.03 0 0 1-.59-4.59c0-1.586.205-3.124.59-4.59m0 9.18a23.848 23.848 0 0 1 8.835 2.535M10.34 6.66a23.847 23.847 0 0 0 8.835-2.535m0 0A23.74 23.74 0 0 0 18.795 3m.38 1.125a23.91 23.91 0 0 1 1.014 5.395m-1.014 8.855c-.118.38-.245.754-.38 1.125m.38-1.125a23.91 23.91 0 0 0 1.014-5.395m0-3.46c.495.413.811 1.035.811 1.73 0 .695-.316 1.317-.811 1.73m0-3.46a24.347 24.347 0 0 1 0 3.46" /></svg>', "order": 3, "is_premium": True},
            {"name": "Performance", "description": "Keep your website fast, secure, and always online for your visitors.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6"><path stroke-linecap="round" stroke-linejoin="round" d="M3.75 13.5l10.5-11.25L12 10.5h8.25L9.75 21.75 12 13.5H3.75Z" /></svg>', "order": 4, "is_premium": True},
            {"name": "E-Commerce", "description": "Everything you need to sell products or services online successfully.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6"><path stroke-linecap="round" stroke-linejoin="round" d="M2.25 3h1.386c.51 0 .955.343 1.087.835l.383 1.437M7.5 14.25a3 3 0 0 0-3 3h15.75m-12.75-3h11.218c1.121-2.3 2.1-4.684 2.924-7.138a60.114 60.114 0 0 0-16.536-1.84M7.5 14.25 5.106 5.272M6 20.25a.75.75 0 1 1-1.5 0 .75.75 0 0 1 1.5 0Zm12.75 0a.75.75 0 1 1-1.5 0 .75.75 0 0 1 1.5 0Z" /></svg>', "order": 5, "is_premium": True},
            {"name": "Communication", "description": "Connect with your customers through various communication channels.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6"><path stroke-linecap="round" stroke-linejoin="round" d="M8.625 12a.375.375 0 1 1-.75 0 .375.375 0 0 1 .75 0Zm0 0H8.25m4.125 0a.375.375 0 1 1-.75 0 .375.375 0 0 1 .75 0Zm0 0H12m4.125 0a.375.375 0 1 1-.75 0 .375.375 0 0 1 .75 0Zm0 0h-.375M21 12c0 4.556-4.03 8.25-9 8.25a9.764 9.764 0 0 1-2.555-.337A5.972 5.972 0 0 1 5.41 20.97a5.969 5.969 0 0 1-.474-.065 4.48 4.48 0 0 0 .978-2.025c.09-.457-.133-.902-.467-1.226C3.93 16.178 3 14.189 3 12c0-4.556 4.03-8.25 9-8.25s9 3.694 9 8.25Z" /></svg>', "order": 6, "is_premium": True},
        ]

        # Define simplified, user-friendly features
        features_data = [
            # ESSENTIAL FEATURES (Always Included)
            {"feature_name": "Mobile-Friendly Design", "feature_description": "Your website works perfectly on phones, tablets, and computers", "feature_category": "Essential", "feature_price": 0.00, "pricing_type": "included", "feature_order": 1, "tier_level": "basic", "is_popular": True, "slug": "mobile-responsive"},
            {"feature_name": "Secure HTTPS Connection", "feature_description": "Keep your website and visitors safe with automatic security", "feature_category": "Essential", "feature_price": 0.00, "pricing_type": "included", "feature_order": 2, "tier_level": "basic", "slug": "https-ssl"},
            {"feature_name": "Contact Form", "feature_description": "Let customers easily get in touch with you", "feature_category": "Essential", "feature_price": 0.00, "pricing_type": "included", "feature_order": 3, "tier_level": "basic", "slug": "contact-form"},
            {"feature_name": "Social Media Links", "feature_description": "Connect your social profiles to grow your following", "feature_category": "Essential", "feature_price": 0.00, "pricing_type": "included", "feature_order": 4, "tier_level": "basic", "slug": "social-links"},
            {"feature_name": "Google Maps", "feature_description": "Show your location so customers can find you easily", "feature_category": "Essential", "feature_price": 0.00, "pricing_type": "included", "feature_order": 5, "tier_level": "basic", "slug": "google-maps"},
            {"feature_name": "Professional Templates", "feature_description": "Beautiful, industry-standard templates optimized for your business type", "feature_category": "Essential", "feature_price": 0.00, "pricing_type": "included", "feature_order": 6, "tier_level": "basic", "slug": "professional-templates"},

            # DESIGN FEATURES (One-time purchase)
            {"feature_name": "Custom Logo Design", "feature_description": "Get a professional logo that represents your brand perfectly", "feature_category": "Design", "feature_price": 75.00, "pricing_type": "one-time", "feature_order": 1, "tier_level": "advanced", "is_popular": True, "slug": "custom-logo"},
            {"feature_name": "Brand Colors & Fonts", "feature_description": "Match your website to your brand with custom colors and fonts", "feature_category": "Design", "feature_price": 50.00, "pricing_type": "one-time", "feature_order": 2, "tier_level": "basic", "slug": "brand-styling"},
            {"feature_name": "Photo Gallery", "feature_description": "Showcase your work or products with beautiful image galleries", "feature_category": "Design", "feature_price": 35.00, "pricing_type": "one-time", "feature_order": 3, "tier_level": "basic", "slug": "photo-gallery"},
            {"feature_name": "Portfolio Showcase", "feature_description": "Display your work with professional portfolio layouts", "feature_category": "Design", "feature_price": 45.00, "pricing_type": "one-time", "feature_order": 4, "tier_level": "basic", "slug": "portfolio-showcase"},
            {"feature_name": "Dark Mode Toggle", "feature_description": "Give visitors the choice between light and dark themes", "feature_category": "Design", "feature_price": 25.00, "pricing_type": "one-time", "feature_order": 5, "tier_level": "basic", "slug": "dark-mode"},
            {"feature_name": "Custom Page Layouts", "feature_description": "Design unique layouts for different pages of your website", "feature_category": "Design", "feature_price": 60.00, "pricing_type": "one-time", "feature_order": 6, "tier_level": "advanced", "slug": "custom-layouts"},
            {"feature_name": "Video Backgrounds", "feature_description": "Add engaging video backgrounds to make your site stand out", "feature_category": "Design", "feature_price": 40.00, "pricing_type": "one-time", "feature_order": 7, "tier_level": "basic", "slug": "video-backgrounds"},

            # MARKETING FEATURES (Monthly subscription)
            {"feature_name": "SEO Optimization", "feature_description": "Help customers find you on Google with search engine optimization", "feature_category": "Marketing", "feature_price": 12.00, "pricing_type": "recurring", "feature_order": 1, "tier_level": "advanced", "stripe_price_id": "price_seo_optimization", "is_popular": True, "slug": "seo-optimization"},
            {"feature_name": "Email Marketing", "feature_description": "Send newsletters and promotions to your customers (1,000 emails/month)", "feature_category": "Marketing", "feature_price": 15.00, "pricing_type": "recurring", "feature_order": 2, "tier_level": "premium", "stripe_price_id": "price_email_marketing", "slug": "email-marketing"},
            {"feature_name": "Customer Reviews", "feature_description": "Collect and display customer reviews to build trust", "feature_category": "Marketing", "feature_price": 8.00, "pricing_type": "recurring", "feature_order": 3, "tier_level": "basic", "stripe_price_id": "price_customer_reviews", "slug": "customer-reviews"},
            {"feature_name": "Newsletter Signup", "feature_description": "Collect email addresses from visitors to grow your mailing list", "feature_category": "Marketing", "feature_price": 6.00, "pricing_type": "recurring", "feature_order": 4, "tier_level": "basic", "stripe_price_id": "price_newsletter_signup", "slug": "newsletter-signup"},
            {"feature_name": "Social Media Feed", "feature_description": "Display your latest social media posts on your website", "feature_category": "Marketing", "feature_price": 10.00, "pricing_type": "recurring", "feature_order": 5, "tier_level": "advanced", "stripe_price_id": "price_social_feed", "slug": "social-media-feed"},
            {"feature_name": "Blog Integration", "feature_description": "Add a professional blog to share updates and improve SEO", "feature_category": "Marketing", "feature_price": 20.00, "pricing_type": "one-time", "feature_order": 6, "tier_level": "basic", "slug": "blog-integration"},

            # PERFORMANCE FEATURES (Monthly subscription)
            {"feature_name": "Speed Optimization", "feature_description": "Make your website load lightning fast for better user experience", "feature_category": "Performance", "feature_price": 8.00, "pricing_type": "recurring", "feature_order": 1, "tier_level": "basic", "stripe_price_id": "price_speed_optimization", "is_popular": True, "slug": "speed-optimization"},
            {"feature_name": "Website Analytics", "feature_description": "Track visitors and understand how people use your website", "feature_category": "Performance", "feature_price": 6.00, "pricing_type": "recurring", "feature_order": 2, "tier_level": "basic", "stripe_price_id": "price_website_analytics", "slug": "website-analytics"},
            {"feature_name": "Daily Backups", "feature_description": "Automatic daily backups to keep your website safe", "feature_category": "Performance", "feature_price": 5.00, "pricing_type": "recurring", "feature_order": 3, "tier_level": "basic", "stripe_price_id": "price_daily_backups", "slug": "daily-backups"},
            {"feature_name": "Security Protection", "feature_description": "Advanced protection against hackers and malware", "feature_category": "Performance", "feature_price": 12.00, "pricing_type": "recurring", "feature_order": 4, "tier_level": "advanced", "stripe_price_id": "price_security_protection", "slug": "security-protection"},
            {"feature_name": "Uptime Monitoring", "feature_description": "Get alerts if your website goes down so you can fix it quickly", "feature_category": "Performance", "feature_price": 5.00, "pricing_type": "recurring", "feature_order": 5, "tier_level": "basic", "stripe_price_id": "price_uptime_monitoring", "slug": "uptime-monitoring"},

            # E-COMMERCE FEATURES (Mixed pricing)
            {"feature_name": "Online Store Setup", "feature_description": "Complete store setup to start selling products online", "feature_category": "E-Commerce", "feature_price": 100.00, "pricing_type": "one-time", "feature_order": 1, "tier_level": "advanced", "is_popular": True, "slug": "online-store-setup"},
            {"feature_name": "Payment Processing", "feature_description": "Accept credit cards, PayPal, and other payment methods", "feature_category": "E-Commerce", "feature_price": 0.00, "pricing_type": "included", "feature_order": 2, "tier_level": "basic", "slug": "payment-processing"},
            {"feature_name": "Product Catalog", "feature_description": "Professional product listings with images, descriptions, and pricing", "feature_category": "E-Commerce", "feature_price": 30.00, "pricing_type": "one-time", "feature_order": 3, "tier_level": "basic", "slug": "product-catalog"},
            {"feature_name": "Shopping Cart", "feature_description": "Full shopping cart functionality for seamless purchasing", "feature_category": "E-Commerce", "feature_price": 25.00, "pricing_type": "one-time", "feature_order": 4, "tier_level": "basic", "slug": "shopping-cart"},
            {"feature_name": "Inventory Management", "feature_description": "Track your products, stock levels, and sales", "feature_category": "E-Commerce", "feature_price": 15.00, "pricing_type": "recurring", "feature_order": 5, "tier_level": "advanced", "stripe_price_id": "price_inventory_management", "slug": "inventory-management"},
            {"feature_name": "Order Processing", "feature_description": "Automated order management and customer notifications", "feature_category": "E-Commerce", "feature_price": 20.00, "pricing_type": "one-time", "feature_order": 6, "tier_level": "basic", "slug": "order-processing"},
            {"feature_name": "Discount Coupons", "feature_description": "Create special offers and discount codes for customers", "feature_category": "E-Commerce", "feature_price": 8.00, "pricing_type": "recurring", "feature_order": 7, "tier_level": "basic", "stripe_price_id": "price_discount_coupons", "slug": "discount-coupons"},

            # COMMUNICATION FEATURES (Mixed pricing)
            {"feature_name": "Live Chat Support", "feature_description": "Chat with customers in real-time to answer questions and help with sales", "feature_category": "Communication", "feature_price": 18.00, "pricing_type": "recurring", "feature_order": 1, "tier_level": "premium", "stripe_price_id": "price_live_chat", "is_popular": True, "slug": "live-chat"},
            {"feature_name": "Appointment Booking", "feature_description": "Let customers book appointments or consultations online", "feature_category": "Communication", "feature_price": 50.00, "pricing_type": "one-time", "feature_order": 2, "tier_level": "advanced", "slug": "appointment-booking"},
            {"feature_name": "Customer Testimonials", "feature_description": "Display customer reviews and testimonials to build trust", "feature_category": "Communication", "feature_price": 20.00, "pricing_type": "one-time", "feature_order": 3, "tier_level": "basic", "slug": "customer-testimonials"},
            {"feature_name": "WhatsApp Integration", "feature_description": "Let customers contact you directly through WhatsApp", "feature_category": "Communication", "feature_price": 15.00, "pricing_type": "one-time", "feature_order": 4, "tier_level": "basic", "slug": "whatsapp-integration"},
            {"feature_name": "FAQ Section", "feature_description": "Answer common questions to help customers and save time", "feature_category": "Communication", "feature_price": 20.00, "pricing_type": "one-time", "feature_order": 5, "tier_level": "basic", "slug": "faq-section"},
            {"feature_name": "Customer Feedback Forms", "feature_description": "Collect valuable feedback to improve your business", "feature_category": "Communication", "feature_price": 25.00, "pricing_type": "one-time", "feature_order": 6, "tier_level": "basic", "slug": "feedback-forms"},

            # SPECIALIZED FEATURES
            {"feature_name": "Menu Display", "feature_description": "Beautiful menu layouts for restaurants and food businesses", "feature_category": "Design", "feature_price": 35.00, "pricing_type": "one-time", "feature_order": 8, "tier_level": "basic", "slug": "menu-display"},
            {"feature_name": "Online Ordering", "feature_description": "Allow customers to place orders directly from your website", "feature_category": "E-Commerce", "feature_price": 60.00, "pricing_type": "one-time", "feature_order": 8, "tier_level": "advanced", "slug": "online-ordering"},
            {"feature_name": "Location Maps", "feature_description": "Interactive maps to help customers find your business", "feature_category": "Essential", "feature_price": 0.00, "pricing_type": "included", "feature_order": 7, "tier_level": "basic", "slug": "location-maps"},
            {"feature_name": "Business Hours", "feature_description": "Display your operating hours and special schedules", "feature_category": "Essential", "feature_price": 0.00, "pricing_type": "included", "feature_order": 8, "tier_level": "basic", "slug": "business-hours"},
            {"feature_name": "Team Profiles", "feature_description": "Showcase your team members with photos and bios", "feature_category": "Design", "feature_price": 30.00, "pricing_type": "one-time", "feature_order": 9, "tier_level": "basic", "slug": "team-profiles"},
            {"feature_name": "Service Listings", "feature_description": "Professional display of your services and pricing", "feature_category": "Design", "feature_price": 25.00, "pricing_type": "one-time", "feature_order": 10, "tier_level": "basic", "slug": "service-listings"},
        ]

        with transaction.atomic():
            # Create Feature Categories
            for category in categories_data:
                ProjectFeatureCategory.objects.update_or_create(
                    name=category['name'],
                    defaults={
                        'description': category['description'],
                        'icon': category['icon'],
                        'order': category['order'],
                        'is_premium': category['is_premium'],
                    }
                )
                self.stdout.write(self.style.SUCCESS(f'Category "{category["name"]}" processed.'))

            # Create Project Features
            for feature in features_data:
                try:
                    feature_category = ProjectFeatureCategory.objects.get(name=feature['feature_category'])
                except ProjectFeatureCategory.DoesNotExist:
                    self.stdout.write(self.style.ERROR(f'Category "{feature["feature_category"]}" not found for feature "{feature["feature_name"]}".'))
                    continue
                
                project_feature, created = ProjectFeature.objects.update_or_create(
                    name=feature['feature_name'],
                    defaults={
                        'description': feature['feature_description'],
                        'category': feature_category,
                        'price': Decimal(str(feature['feature_price'])),
                        'pricing_type': feature['pricing_type'],
                        'order': feature['feature_order'],
                        'tier_level': feature.get('tier_level', 'basic'),
                        'stripe_price_id': feature.get('stripe_price_id', None),
                        'is_popular': feature.get('is_popular', False),
                        'is_active': True,
                    }
                )

                action = "created" if created else "updated"
                self.stdout.write(self.style.SUCCESS(f'Feature "{feature["feature_name"]}" {action}.'))

        self.stdout.write(self.style.SUCCESS('✅ Feature population completed successfully!'))
        self.stdout.write(self.style.SUCCESS('📊 Summary:'))
        self.stdout.write(self.style.SUCCESS(f'   Categories: {len(categories_data)}'))
        self.stdout.write(self.style.SUCCESS(f'   Features: {len(features_data)}'))
        self.stdout.write(self.style.SUCCESS(f'   Essential features: {len([f for f in features_data if f["feature_category"] == "Essential"])}'))
        self.stdout.write(self.style.SUCCESS(f'   Paid features: {len([f for f in features_data if f["feature_price"] > 0])}'))