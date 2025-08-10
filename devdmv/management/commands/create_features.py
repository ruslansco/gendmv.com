from django.core.management.base import BaseCommand
from django.db import transaction
from ...models import ProjectFeature, ProjectFeatureCategory
from decimal import Decimal

class Command(BaseCommand):
    help = 'Populates the database with project features and categories for the SaaS platform'

    def handle(self, *args, **options):
        # Define feature categories
        categories_data = [
            {"name": "Core", "description": "Fundamental building blocks every app needs — reliable, secure, and always included.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M11.48 3.499a.562.562 0 0 1 1.04 0l2.125 5.111a.563.563 0 0 0 .475.345l5.518.442c.499.04.701.663.321.988l-4.204 3.602a.563.563 0 0 0-.182.557l1.285 5.385a.562.562 0 0 1-.84.61l-4.725-2.885a.562.562 0 0 0-.586 0L6.982 20.54a.562.562 0 0 1-.84-.61l1.285-5.386a.562.562 0 0 0-.182-.557l-4.204-3.602a.562.562 0 0 1 .321-.988l5.518-.442a.563.563 0 0 0 .475-.345L11.48 3.5Z" /></svg>', "order": 1, "is_premium": False},
            {"name": "Design", "description": "Advanced customization tools to craft elegant layouts, brand-specific visuals, and pixel-perfect interfaces.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M9.53 16.122a3 3 0 0 0-5.78 1.128 2.25 2.25 0 0 1-2.4 2.245 4.5 4.5 0 0 0 8.4-2.245c0-.399-.078-.78-.22-1.128Zm0 0a15.998 15.998 0 0 0 3.388-1.62m-5.043-.025a15.994 15.994 0 0 0 1.622-3.395m3.42 3.42a15.995 15.995 0 0 0 4.764-4.648l3.876-5.814a1.151 1.151 0 0 0-1.597-1.597L14.146 6.32a15.996 15.996 0 0 0-4.649 4.763m3.42 3.42a6.776 6.776 0 0 0-3.42-3.42" /></svg>', "order": 2, "is_premium": True},
            {"name": "Performance", "description": "Enhancements that boost speed, scalability, and stability — delivering a seamless user experience across all devices.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M3.75 13.5l10.5-11.25L12 10.5h8.25L9.75 21.75 12 13.5H3.75Z" /></svg>', "order": 3, "is_premium": True},
            {"name": "Marketing", "description": "Smart tools to drive traffic, optimize visibility, and convert visitors into customers or subscribers.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M3.75 3v11.25A2.25 2.25 0 0 0 6 16.5h2.25M3.75 3h-1.5m1.5 0h16.5m0 0h1.5m-1.5 0v11.25A2.25 2.25 0 0 1 18 16.5h-2.25m-7.5 0h7.5m-7.5 0-1 3m8.5-3 1 3m0 0 .5 1.5m-.5-1.5h-9.5m0 0-.5 1.5m.75-9 3-3 2.148 2.148A12.061 12.061 0 0 1 16.5 7.605" /></svg>', "order": 4, "is_premium": True},
            {"name": "E-Commerce", "description": "Robust features for selling products or services online — from secure checkouts to inventory management.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M2.25 3h1.386c.51 0 .955.343 1.087.835l.383 1.437M7.5 14.25a3 3 0 0 0-3 3h15.75m-12.75-3h11.218c1.121-2.3 2.1-4.684 2.924-7.138a60.114 60.114 0 0 0-16.536-1.84M7.5 14.25 5.106 5.272M6 20.25a.75.75 0 1 1-1.5 0 .75.75 0 0 1 1.5 0Zm12.75 0a.75.75 0 1 1-1.5 0 .75.75 0 0 1 1.5 0Z" /></svg>', "order": 5, "is_premium": True},
            {"name": "Engagement", "description": "Interactive tools designed to connect with users, collect feedback, and build lasting relationships.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M20.25 8.511c.884.284 1.5 1.128 1.5 2.097v4.286c0 1.136-.847 2.1-1.98 2.193-.34.027-.68.052-1.02.072v3.091l-3-3c-1.354 0-2.694-.055-4.02-.163a2.115 2.115 0 0 1-.825-.242m9.345-8.334a2.126 2.126 0 0 0-.476-.095 48.64 48.64 0 0 0-8.048 0c-1.131.094-1.976 1.057-1.976 2.192v4.286c0 .837.46 1.58 1.155 1.951m9.345-8.334V6.637c0-1.621-1.152-3.026-2.76-3.235A48.455 48.455 0 0 0 11.25 3c-2.115 0-4.198.137-6.24.402-1.608.209-2.76 1.614-2.76 3.235v6.226c0 1.621 1.152 3.026 2.76 3.235.577.075 1.157.14 1.74.194V21l4.155-4.155" /></svg>', "order": 6, "is_premium": True},
            {"name": "Support", "description": "Maintenance, monitoring, and reliability features to keep your app running smoothly around the clock.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75 11.25 15 15 9.75m-3-7.036A11.959 11.959 0 0 1 3.598 6 11.99 11.99 0 0 0 3 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016A11.957 11.957 0 0 1 12 2.714Z" /></svg>', "order": 7, "is_premium": True},
            {"name": "Mobile", "description": "Mobile-optimized features to ensure your app performs beautifully on any smartphone or tablet.", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M10.5 1.5H8.25A2.25 2.25 0 0 0 6 3.75v16.5a2.25 2.25 0 0 0 2.25 2.25h7.5A2.25 2.25 0 0 0 18 20.25V3.75a2.25 2.25 0 0 0-2.25-2.25H13.5m-3 0V3h3V1.5m-3 0h3m-3 18.75h3" /></svg>', "order": 8, "is_premium": True},
        ]

        # Define features with category references
        features_data = [
            # Core (Included in Starter)
            {"feature_name": "Responsive Design", "feature_description": "Adapts seamlessly to any device with Tailwind CSS.", "feature_category": "Core", "feature_price": 0.00, "pricing_type": "included", "feature_order": 1, "tier_level": "basic", "is_popular": True, "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M10.5 1.5H8.25A2.25 2.25 0 0 0 6 3.75v16.5a2.25 2.25 0 0 0 2.25 2.25h7.5A2.25 2.25 0 0 0 18 20.25V3.75a2.25 2.25 0 0 0-2.25-2.25H13.5m-3 0V3h3V1.5m-3 0h3m-3 18.75h3" /></svg>'},
            {"feature_name": "SSL Certificate", "feature_description": "Free HTTPS encryption for secure browsing.", "feature_category": "Core", "feature_price": 0.00, "pricing_type": "included", "feature_order": 2, "tier_level": "basic", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M16.5 10.5V6.75a4.5 4.5 0 1 0-9 0v3.75m-.75 11.25h10.5a2.25 2.25 0 0 0 2.25-2.25v-6.75a2.25 2.25 0 0 0-2.25-2.25H6.75a2.25 2.25 0 0 0-2.25 2.25v6.75a2.25 2.25 0 0 0 2.25 2.25Z" /></svg>'},
            {"feature_name": "Social Media Links", "feature_description": "Connect your site to social profiles.", "feature_category": "Core", "feature_price": 0.00, "pricing_type": "included", "feature_order": 3, "tier_level": "basic", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M13.19 8.688a4.5 4.5 0 0 1 1.242 7.244l-4.5 4.5a4.5 4.5 0 0 1-6.364-6.364l1.757-1.757m13.35-.622 1.757-1.757a4.5 4.5 0 0 0-6.364-6.364l-4.5 4.5a4.5 4.5 0 0 0 1.242 7.244" /></svg>'},
            {"feature_name": "Basic Contact Form", "feature_description": "Simple form for visitor inquiries.", "feature_category": "Core", "feature_price": 0.00, "pricing_type": "included", "feature_order": 4, "tier_level": "basic", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M21.75 6.75v10.5a2.25 2.25 0 0 1-2.25 2.25h-15a2.25 2.25 0 0 1-2.25-2.25V6.75m19.5 0A2.25 2.25 0 0 0 19.5 4.5h-15a2.25 2.25 0 0 0-2.25 2.25m19.5 0v.243a2.25 2.25 0 0 1-1.07 1.916l-7.5 4.615a2.25 2.25 0 0 1-2.36 0L3.32 8.91a2.25 2.25 0 0 1-1.07-1.916V6.75" /></svg>'},
            {"feature_name": "SEO Starter", "feature_description": "Basic meta tags and sitemap for search engines.", "feature_category": "Core", "feature_price": 0.00, "pricing_type": "included", "feature_order": 5, "tier_level": "basic", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="m21 21-5.197-5.197m0 0A7.5 7.5 0 1 0 5.196 5.196a7.5 7.5 0 0 0 10.607 10.607Z" /></svg>'},

            # Design (One-Time)
            {"feature_name": "Custom Branding", "feature_description": "Logo, colors, and fonts tailored to your brand.", "feature_category": "Design", "feature_price": 99.00, "pricing_type": "one-time", "feature_order": 1, "tier_level": "advanced", "is_popular": True, "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M9.53 16.122a3 3 0 0 0-5.78 1.128 2.25 2.25 0 0 1-2.4 2.245 4.5 4.5 0 0 0 8.4-2.245c0-.399-.078-.78-.22-1.128Zm0 0a15.998 15.998 0 0 0 3.388-1.62m-5.043-.025a15.994 15.994 0 0 0 1.622-3.395m3.42 3.42a15.995 15.995 0 0 0 4.764-4.648l3.876-5.814a1.151 1.151 0 0 0-1.597-1.597L14.146 6.32a15.996 15.996 0 0 0-4.649 4.763m3.42 3.42a6.776 6.776 0 0 0-3.42-3.42" /></svg>'},
            {"feature_name": "Dynamic Animations", "feature_description": "Subtle Tailwind animations for a modern feel.", "feature_category": "Design", "feature_price": 59.00, "pricing_type": "one-time", "feature_order": 2, "tier_level": "basic", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M9.813 15.904 9 18.75l-.813-2.846a4.5 4.5 0 0 0-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 0 0 3.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 0 0 3.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 0 0-3.09 3.09ZM18.259 8.715 18 9.75l-.259-1.035a3.375 3.375 0 0 0-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 0 0 2.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 0 0 2.456 2.456L21.75 6l-1.035.259a3.375 3.375 0 0 0-2.456 2.456ZM16.894 20.567 16.5 21.75l-.394-1.183a2.25 2.25 0 0 0-1.423-1.423L13.5 18.75l1.183-.394a2.25 2.25 0 0 0 1.423-1.423l.394-1.183.394 1.183a2.25 2.25 0 0 0 1.423 1.423l1.183.394-1.183.394a2.25 2.25 0 0 0-1.423 1.423Z" /></svg>'},
            {"feature_name": "Dark Mode", "feature_description": "Sleek dark theme toggle for your site.", "feature_category": "Design", "feature_price": 49.00, "pricing_type": "one-time", "feature_order": 3, "tier_level": "basic", "is_popular": True, "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M21.752 15.002A9.72 9.72 0 0 1 18 15.75c-5.385 0-9.75-4.365-9.75-9.75 0-1.33.266-2.597.748-3.752A9.753 9.753 0 0 0 3 11.25C3 16.635 7.365 21 12.75 21a9.753 9.753 0 0 0 9.002-5.998Z" /></svg>'},
            {"feature_name": "Portfolio Gallery", "feature_description": "Showcase work with stunning grids.", "feature_category": "Design", "feature_price": 79.00, "pricing_type": "one-time", "feature_order": 4, "tier_level": "advanced", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M6 6.878V6a2.25 2.25 0 0 1 2.25-2.25h7.5A2.25 2.25 0 0 1 18 6v.878m-12 0c.235-.083.487-.128.75-.128h10.5c.263 0 .515.045.75.128m-12 0A2.25 2.25 0 0 0 4.5 9v.878m13.5-3A2.25 2.25 0 0 1 19.5 9v.878m-12 0c.235-.083.487-.128.75-.128h10.5c.263 0 .515.045.75.128m-12 0A2.25 2.25 0 0 0 4.5 12v6a2.25 2.25 0 0 0 2.25 2.25h10.5A2.25 2.25 0 0 0 19.5 18v-6a2.25 2.25 0 0 0-2.25-2.25h-10.5A2.25 2.25 0 0 0 4.5 12Z" /></svg>'},
            {"feature_name": "Custom Fonts", "feature_description": "Integrate premium Google Fonts or custom uploads.", "feature_category": "Design", "feature_price": 39.00, "pricing_type": "one-time", "feature_order": 5, "tier_level": "basic", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25M9 16.5v.75m3-3v3M15 12v5.25m-4.5-15H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z" /></svg>'},

            # Performance (Recurring)
            {"feature_name": "Performance Boost", "feature_description": "Caching and CDN for faster load times.", "feature_category": "Performance", "feature_price": 15.00, "pricing_type": "recurring", "feature_order": 1, "tier_level": "advanced", "stripe_price_id": "price_performance_boost", "is_popular": True, "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M3.75 13.5l10.5-11.25L12 10.5h8.25L9.75 21.75 12 13.5H3.75Z" /></svg>'},
            {"feature_name": "Firewall Shield", "feature_description": "Protect against hackers and malware.", "feature_category": "Performance", "feature_price": 19.00, "pricing_type": "recurring", "feature_order": 2, "tier_level": "premium", "stripe_price_id": "price_firewall_shield", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75 11.25 15 15 9.75M21 12c0 1.268-.63 2.39-1.593 3.068a3.745 3.745 0 0 1-1.043 3.296 3.745 3.745 0 0 1-3.296 1.043A3.745 3.745 0 0 1 12 21c-1.268 0-2.39-.63-3.068-1.593a3.746 3.746 0 0 1-3.296-1.043 3.745 3.745 0 0 1-1.043-3.296A3.745 3.745 0 0 1 3 12c0-1.268.63-2.39 1.593-3.068a3.745 3.745 0 0 1 1.043-3.296 3.746 3.746 0 0 1 3.296-1.043A3.746 3.746 0 0 1 12 3c1.268 0 2.39.63 3.068 1.593a3.746 3.746 0 0 1 3.296 1.043 3.746 3.746 0 0 1 1.043 3.296A3.745 3.745 0 0 1 21 12Z" /></svg>'},
            {"feature_name": "Daily Backups", "feature_description": "Automatic daily backups for peace of mind.", "feature_category": "Performance", "feature_price": 9.00, "pricing_type": "recurring", "feature_order": 3, "tier_level": "basic", "stripe_price_id": "price_daily_backups", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M20.25 7.5v-.75a2.25 2.25 0 0 0-2.25-2.25h-13.5a2.25 2.25 0 0 0-2.25 2.25v13.5a2.25 2.25 0 0 0 2.25 2.25h13.5a2.25 2.25 0 0 0 2.25-2.25v-.75m-18 0V9m18 0V6.75m-9 7.5v3" /></svg>'},
            {"feature_name": "Image Optimization", "feature_description": "Compress images for faster loading.", "feature_category": "Performance", "feature_price": 12.00, "pricing_type": "recurring", "feature_order": 4, "tier_level": "advanced", "stripe_price_id": "price_image_optimization", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="m2.25 15.75 5.159-5.159a2.25 2.25 0 0 1 3.182 0l5.159 5.159m-1.5-1.5 1.409-1.409a2.25 2.25 0 0 1 3.182 0l2.909 2.909m-18 0 1.409-1.409a2.25 2.25 0 0 1 3.182 0l2.909 2.909m-18 0 4.159-4.159a2.25 2.25 0 0 1 3.182 0l4.159 4.159m0-7.5a3 3 0 1 1 0 6 3 3 0 0 1 0-6Zm9 12.75H21.75a2.25 2.25 0 0 0 2.25-2.25V6.75a2.25 2.25 0 0 0-2.25-2.25H6.75a2.25 2.25 0 0 0-2.25 2.25v9m0 0H2.25" /></svg>'},
            {"feature_name": "Uptime Monitoring", "feature_description": "Real-time alerts if your site goes down.", "feature_category": "Performance", "feature_price": 7.00, "pricing_type": "recurring", "feature_order": 5, "tier_level": "basic", "stripe_price_id": "price_uptime_monitoring", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M12 6v6h4.5m4.5 0a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z" /></svg>'},

            # Marketing (Mixed)
            {"feature_name": "Email Marketing", "feature_description": "Send 5,000 emails/month to engage users.", "feature_category": "Marketing", "feature_price": 19.00, "pricing_type": "recurring", "feature_order": 1, "tier_level": "premium", "stripe_price_id": "price_email_marketing", "is_popular": True, "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M21.75 6.75v10.5a2.25 2.25 0 0 1-2.25 2.25h-15a2.25 2.25 0 0 1-2.25-2.25V6.75m19.5 0A2.25 2.25 0 0 0 19.5 4.5h-15a2.25 2.25 0 0 0-2.25 2.25m19.5 0v.243a2.25 2.25 0 0 1-1.07 1.916l-7.5 4.615a2.25 2.25 0 0 1-2.36 0L3.32 8.91a2.25 2.25 0 0 1-1.07-1.916V6.75" /></svg>'},
            {"feature_name": "SEO Pro", "feature_description": "Advanced SEO with keyword tools and analytics.", "feature_category": "Marketing", "feature_price": 15.00, "pricing_type": "recurring", "feature_order": 2, "tier_level": "advanced", "stripe_price_id": "price_seo_pro", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="m21 21-5.197-5.197m0 0A7.5 7.5 0 1 0 5.196 5.196a7.5 7.5 0 0 0 10.607 10.607ZM10.5 7.5v6m3-3h-6" /></svg>'},
            {"feature_name": "Sales Funnels", "feature_description": "Guide visitors to conversion with funnels.", "feature_category": "Marketing", "feature_price": 25.00, "pricing_type": "recurring", "feature_order": 3, "tier_level": "premium", "stripe_price_id": "price_sales_funnels", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M3.75 3v11.25A2.25 2.25 0 0 0 6 16.5h2.25M3.75 3h-1.5m1.5 0h16.5m0 0h1.5m-1.5 0v11.25A2.25 2.25 0 0 1 18 16.5h-2.25m-7.5 0h7.5m-7.5 0-1 3m8.5-3 1 3m0 0 .5 1.5m-.5-1.5h-9.5m0 0-.5 1.5M9 11.25V14h6v-2.75m-6-3h6" /></svg>'},
            {"feature_name": "Social Proof", "feature_description": "Show real-time actions for credibility.", "feature_category": "Marketing", "feature_price": 9.00, "pricing_type": "recurring", "feature_order": 4, "tier_level": "basic", "stripe_price_id": "price_social_proof", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M11.48 3.499a.562.562 0 0 1 1.04 0l2.125 5.111a.563.563 0 0 0 .475.345l5.518.442c.499.04.701.663.321.988l-4.204 3.602a.563.563 0 0 0-.182.557l1.285 5.385a.562.562 0 0 1-.84.61l-4.725-2.885a.562.562 0 0 0-.586 0L6.982 20.54a.562.562 0 0 1-.84-.61l1.285-5.386a.562.562 0 0 0-.182-.557l-4.204-3.602a.562.562 0 0 1 .321-.988l5.518-.442a.563.563 0 0 0 .475-.345L11.48 3.5Z" /></svg>'},
            {"feature_name": "Analytics Dashboard", "feature_description": "Track visitors with detailed insights.", "feature_category": "Marketing", "feature_price": 12.00, "pricing_type": "recurring", "feature_order": 5, "tier_level": "advanced", "stripe_price_id": "price_analytics_dashboard", "is_popular": True, "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M3 13.125C3 12.504 3.504 12 4.125 12h2.25c.621 0 1.125.504 1.125 1.125v6.75C7.5 20.496 6.996 21 6.375 21h-2.25A1.125 1.125 0 0 1 3 19.875v-6.75ZM9.75 8.625c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125v11.25c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 0 1-1.125-1.125V8.625ZM16.5 4.125c0-.621.504-1.125 1.125-1.125h2.25C20.496 3 21 3.504 21 4.125v15.75c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 0 1-1.125-1.125V4.125Z" /></svg>'},

            # E-Commerce (Mixed)
            {"feature_name": "Stripe Payments", "feature_description": "Accept credit cards with Stripe.", "feature_category": "E-Commerce", "feature_price": 0.00, "pricing_type": "included", "feature_order": 1, "tier_level": "basic", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M2.25 8.25h19.5M2.25 9h19.5m-16.5 5.25h6m-6 2.25h3m-3.75 3h15a2.25 2.25 0 0 0 2.25-2.25V6.75A2.25 2.25 0 0 0 19.5 4.5h-15a2.25 2.25 0 0 0-2.25 2.25v12A2.25 2.25 0 0 0 4.5 21Z" /></svg>'},
            {"feature_name": "Product Manager", "feature_description": "Manage inventory with a simple dashboard.", "feature_category": "E-Commerce", "feature_price": 0.00, "pricing_type": "included", "feature_order": 2, "tier_level": "basic", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M3.75 6A2.25 2.25 0 0 1 6 3.75h2.25A2.25 2.25 0 0 1 10.5 6v2.25a2.25 2.25 0 0 1-2.25 2.25H6a2.25 2.25 0 0 1-2.25-2.25V6ZM3.75 15.75A2.25 2.25 0 0 1 6 13.5h2.25a2.25 2.25 0 0 1 2.25 2.25V18a2.25 2.25 0 0 1-2.25 2.25H6A2.25 2.25 0 0 1 3.75 18v-2.25ZM13.5 6a2.25 2.25 0 0 1 2.25-2.25H18A2.25 2.25 0 0 1 20.25 6v2.25A2.25 2.25 0 0 1 18 10.5h-2.25a2.25 2.25 0 0 1-2.25-2.25V6ZM13.5 15.75a2.25 2.25 0 0 1 2.25-2.25H18a2.25 2.25 0 0 1 2.25 2.25V18A2.25 2.25 0 0 1 18 20.25h-2.25A2.25 2.25 0 0 1 13.5 18v-2.25Z" /></svg>'},
            {"feature_name": "Cart Recovery", "feature_description": "Email reminders for abandoned carts.", "feature_category": "E-Commerce", "feature_price": 15.00, "pricing_type": "recurring", "feature_order": 3, "tier_level": "premium", "stripe_price_id": "price_cart_recovery", "is_popular": True, "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M2.25 3h1.386c.51 0 .955.343 1.087.835l.383 1.437M7.5 14.25a3 3 0 0 0-3 3h15.75m-12.75-3h11.218c1.121-2.3 2.1-4.684 2.924-7.138a60.114 60.114 0 0 0-16.536-1.84M7.5 14.25 5.106 5.272M6 20.25a.75.75 0 1 1-1.5 0 .75.75 0 0 1 1.5 0Zm12.75 0a.75.75 0 1 1-1.5 0 .75.75 0 0 1 1.5 0Z" /></svg>'},
            {"feature_name": "Coupon System", "feature_description": "Create discounts to boost sales.", "feature_category": "E-Commerce", "feature_price": 0.00, "pricing_type": "included", "feature_order": 4, "tier_level": "basic", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M16.5 6v.75m0 3v.75m0 3v.75m0 3V18m-9-5.25h5.25M7.5 15h3M3.375 5.25c-.621 0-1.125.504-1.125 1.125v3.026a2.999 2.999 0 0 1 0 5.198v3.026c0 .621.504 1.125 1.125 1.125h17.25c.621 0 1.125-.504 1.125-1.125v-3.026a2.999 2.999 0 0 1 0-5.198V6.375c0-.621-.504-1.125-1.125-1.125H3.375Z" /></svg>'},
            {"feature_name": "Subscription Plans", "feature_description": "Sell recurring products or services.", "feature_category": "E-Commerce", "feature_price": 99.00, "pricing_type": "one-time", "feature_order": 5, "tier_level": "advanced", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M8.25 18.75a1.5 1.5 0 0 1-3 0m3 0a1.5 1.5 0 0 0-3 0m3 0h6m-9 0H3.375a1.125 1.125 0 0 1-1.125-1.125V14.25m17.25 4.5a1.5 1.5 0 0 1-3 0m3 0a1.5 1.5 0 0 0-3 0m3 0h1.125c.621 0 1.125-.504 1.125-1.125V14.25M8.25 18.75h1.5V15m-9 3.75h9M3.75 6h16.5m-16.5 4.5h16.5m-16.5 4.5h16.5" /></svg>'},

            # Engagement (Mixed)
            {"feature_name": "AI Chatbot", "feature_description": "24/7 visitor support with an AI assistant.", "feature_category": "Engagement", "feature_price": 15.00, "pricing_type": "recurring", "feature_order": 1, "tier_level": "premium", "stripe_price_id": "price_ai_chatbot", "is_popular": True, "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M8.625 12a.375.375 0 1 1-.75 0 .375.375 0 0 1 .75 0Zm0 0H8.25m4.125 0a.375.375 0 1 1-.75 0 .375.375 0 0 1 .75 0Zm0 0H12m4.125 0a.375.375 0 1 1-.75 0 .375.375 0 0 1 .75 0Zm0 0h-.375M21 12c0 4.556-4.03 8.25-9 8.25a9.764 9.764 0 0 1-2.555-.337A5.972 5.972 0 0 1 5.41 20.97a5.969 5.969 0 0 1-.474-.065 4.48 4.48 0 0 0 .978-2.025c.09-.457-.133-.902-.467-1.226C3.93 16.178 3 14.189 3 12c0-4.556 4.03-8.25 9-8.25s9 3.694 9 8.25Z" /></svg>'},
            {"feature_name": "Live Chat", "feature_description": "Real-time support for your visitors.", "feature_category": "Engagement", "feature_price": 99.00, "pricing_type": "one-time", "feature_order": 2, "tier_level": "advanced", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M20.25 8.511c.884.284 1.5 1.128 1.5 2.097v4.286c0 1.136-.847 2.1-1.98 2.193-.34.027-.68.052-1.02.072v3.091l-3-3c-1.354 0-2.694-.055-4.02-.163a2.115 2.115 0 0 1-.825-.242m9.345-8.334a2.126 2.126 0 0 0-.476-.095 48.64 48.64 0 0 0-8.048 0c-1.131.094-1.976 1.057-1.976 2.192v4.286c0 .837.46 1.58 1.155 1.951m9.345-8.334V6.637c0-1.621-1.152-3.026-2.76-3.235A48.455 48.455 0 0 0 11.25 3c-2.115 0-4.198.137-6.24.402-1.608.209-2.76 1.614-2.76 3.235v6.226c0 1.621 1.152 3.026 2.76 3.235.577.075 1.157.14 1.74.194V21l4.155-4.155" /></svg>'},
            {"feature_name": "Polls & Surveys", "feature_description": "Gather feedback with interactive forms.", "feature_category": "Engagement", "feature_price": 49.00, "pricing_type": "one-time", "feature_order": 3, "tier_level": "basic", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M3.75 12h16.5m-16.5 3.75h16.5M3.75 19.5h16.5M5.625 4.5h12.75a1.125 1.125 0 0 1 0 2.25H5.625a1.125 1.125 0 0 1 0-2.25Z" /></svg>'},
            {"feature_name": "Gamification", "feature_description": "Add points, badges, and rewards.", "feature_category": "Engagement", "feature_price": 79.00, "pricing_type": "one-time", "feature_order": 4, "tier_level": "advanced", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M16.5 18.75h-9m9 0a3 3 0 0 1-3 3m3-3a6 6 0 0 0 3-5.25V9a3 3 0 0 0-3-3m0 12.75h-9m9 0a6 6 0 0 1-3-5.25m-6 5.25a3 3 0 0 0 3-3m0 0V9a6 6 0 0 0-3-5.25m0 15.75a3 3 0 0 1-3-3m0 0a6 6 0 0 1 3-5.25V9a3 3 0 0 1 3-3" /></svg>'},
            {"feature_name": "Referral Program", "feature_description": "Reward users for inviting others.", "feature_category": "Engagement", "feature_price": 12.00, "pricing_type": "recurring", "feature_order": 5, "tier_level": "advanced", "stripe_price_id": "price_referral_program", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M18 7.5v3m0 0v3m0-3h3m-3 0h-3m-2.25-4.125a3.375 3.375 0 1 1-6.75 0 3.375 3.375 0 0 1 6.75 0ZM3 19.235v-.11a6.375 6.375 0 0 1 12.75 0v.109A12.318 12.318 0 0 1 9.374 21c-2.331 0-4.512-.645-6.374-1.766Z" /></svg>'},

            # Support (Recurring)
            {"feature_name": "Priority Support", "feature_description": "Fast, expert help within 24 hours.", "feature_category": "Support", "feature_price": 15.00, "pricing_type": "recurring", "feature_order": 1, "tier_level": "premium", "stripe_price_id": "price_priority_support", "is_popular": True, "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75 11.25 15 15 9.75m-3-7.036A11.959 11.959 0 0 1 3.598 6 11.99 11.99 0 0 0 3 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016A11.957 11.957 0 0 1 12 2.714Z" /></svg>'},
            {"feature_name": "Monthly Updates", "feature_description": "Regular updates and security patches.", "feature_category": "Support", "feature_price": 9.00, "pricing_type": "recurring", "feature_order": 2, "tier_level": "basic", "stripe_price_id": "price_monthly_maintenance", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M11.42 15.17 17.25 21A2.652 2.652 0 0 0 21 17.25l-5.877-5.877M11.42 15.17l2.496-3.03c.317-.384.74-.626 1.208-.766M11.42 15.17l-4.655 5.653a2.548 2.548 0 1 1-3.586-3.586l6.837-5.63m5.108-.233c.55-.164 1.163-.188 1.743-.14a4.5 4.5 0 0 0 4.486-5.389l-1.838 1.838c-.853.853-1.415 1.415-2.268 2.268l-1.838-1.838a4.5 4.5 0 0 0-5.389 4.486c.048.58.024 1.193-.14 1.743m.14-1.743a4.5 4.5 0 0 0-.766 1.208l-3.03 2.496" /></svg>'},
            {"feature_name": "Security Audits", "feature_description": "Monthly checks for vulnerabilities.", "feature_category": "Support", "feature_price": 12.00, "pricing_type": "recurring", "feature_order": 3, "tier_level": "advanced", "stripe_price_id": "price_security_audits", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M21 12a2.25 2.25 0 0 0-2.25-2.25H15a3 3 0 1 1-6 0H5.25A2.25 2.25 0 0 0 3 12m18 0v6a2.25 2.25 0 0 1-2.25 2.25H5.25A2.25 2.25 0 0 1 3 18v-6m18 0V9M3 12V9m18 0a2.25 2.25 0 0 0-2.25-2.25H5.25A2.25 2.25 0 0 0 3 9" /></svg>'},
            {"feature_name": "User Training", "feature_description": "Video guides to manage your site.", "feature_category": "Support", "feature_price": 49.00, "pricing_type": "one-time", "feature_order": 4, "tier_level": "basic", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M12 6.042A8.967 8.967 0 0 0 6 3.75c-1.052 0-2.062.18-3 .512v14.25A8.987 8.987 0 0 1 6 18c2.305 0 4.408.867 6 2.292m0-14.25a8.966 8.966 0 0 1 6-2.292c1.052 0 2.062.18 3 .512v14.25A8.987 8.987 0 0 0 18 18a8.967 8.967 0 0 0-6 2.292m0-14.25v14.25" /></svg>'},
            {"feature_name": "Custom Support Plan", "feature_description": "Tailored support with a dedicated agent.", "feature_category": "Support", "feature_price": 29.00, "pricing_type": "recurring", "feature_order": 5, "tier_level": "premium", "stripe_price_id": "price_custom_support", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M17.982 18.725A7.488 7.488 0 0 0 12 15.75a7.488 7.488 0 0 0-5.982 2.975m11.964 0v-.91A12.946 12.946 0 0 0 12 13.5c-2.326 0-4.515.638-6.382 1.824m11.964 4.001A17.873 17.873 0 0 0 12 20.25c-2.421 0-4.72-.484-6.582-1.375m11.964 0c-.02-.316-.032-.632-.032-.951 0-2.625-1.182-4.977-3.018-6.548A5.241 5.241 0 0 0 12 9.75c-1.33 0-2.55.496-3.482 1.314C6.682 12.635 5.5 14.987 5.5 17.612c0 .32-.012.636-.032.951" /></svg>'},

            # Mobile (Mixed)
            {"feature_name": "Progressive Web App", "feature_description": "Offline access and app-like experience.", "feature_category": "Mobile", "feature_price": 149.00, "pricing_type": "one-time", "feature_order": 1, "tier_level": "premium", "is_popular": True, "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M10.5 1.5H8.25A2.25 2.25 0 0 0 6 3.75v16.5a2.25 2.25 0 0 0 2.25 2.25h7.5A2.25 2.25 0 0 0 18 20.25V3.75a2.25 2.25 0 0 0-2.25-2.25H13.5m-3 0V3h3V1.5m-3 0h3m-3 18.75h3" /></svg>'},
            {"feature_name": "Push Notifications", "feature_description": "Send alerts to mobile users.", "feature_category": "Mobile", "feature_price": 99.00, "pricing_type": "one-time", "feature_order": 2, "tier_level": "advanced", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M14.857 17.082a23.848 23.848 0 0 0 5.454-1.31A8.967 8.967 0 0 1 18 9.75V9A6 6 0 0 0 6 9v.75a8.967 8.967 0 0 1-2.312 6.022c1.733.64 3.56 1.085 5.455 1.31m5.714 0a24.255 24.255 0 0 1-5.714 0m5.714 0a3 3 0 1 1-5.714 0M3.124 7.5A8.969 8.969 0 0 1 5.292 3m13.416 0a8.969 8.969 0 0 1 2.168 4.5" /></svg>'},
            {"feature_name": "Mobile Analytics", "feature_description": "Track mobile-specific user behavior.", "feature_category": "Mobile", "feature_price": 12.00, "pricing_type": "recurring", "feature_order": 3, "tier_level": "advanced", "stripe_price_id": "price_mobile_analytics", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M3 13.125C3 12.504 3.504 12 4.125 12h2.25c.621 0 1.125.504 1.125 1.125v6.75C7.5 20.496 6.996 21 6.375 21h-2.25A1.125 1.125 0 0 1 3 19.875v-6.75ZM9.75 8.625c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125v11.25c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 0 1-1.125-1.125V8.625ZM16.5 4.125c0-.621.504-1.125 1.125-1.125h2.25C20.496 3 21 3.504 21 4.125v15.75c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 0 1-1.125-1.125V4.125Z" /></svg>'},
            {"feature_name": "AMP Support", "feature_description": "Accelerated Mobile Pages for speed.", "feature_category": "Mobile", "feature_price": 12.00, "pricing_type": "recurring", "feature_order": 3, "tier_level": "advanced", "stripe_price_id": "price_mobile_analytics", "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6"><path stroke-linecap="round" stroke-linejoin="round" d="M10.5 6a7.5 7.5 0 1 0 7.5 7.5h-7.5V6Z" /><path stroke-linecap="round" stroke-linejoin="round" d="M13.5 10.5H21A7.5 7.5 0 0 0 13.5 3v7.5Z" /></svg>'},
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
                    name=feature['feature_name'],  # This expects 'name', but your data might have 'feature_name'
                    defaults={
                        'description': feature['feature_description'],
                        'category': feature_category,
                        'price': Decimal(str(feature['feature_price'])),
                        'pricing_type': feature['pricing_type'],
                        'order': feature['feature_order'],
                        'tier_level': feature['tier_level'],
                        'stripe_price_id': feature.get('stripe_price_id', None),
                        'is_enabled': True,
                        'is_active': True,
                    }
                )
                # Handle dependencies
                if 'dependencies' in feature:
                    for dep_name in feature['dependencies']:
                        try:
                            dep = ProjectFeature.objects.get(name=dep_name)
                            project_feature.dependencies.add(dep)
                        except ProjectFeature.DoesNotExist:
                            self.stdout.write(self.style.WARNING(f'Dependency "{dep_name}" not found for feature "{feature["feature_name"]}".'))

                action = "created" if created else "updated"
                self.stdout.write(self.style.SUCCESS(f'Feature "{feature["feature_name"]}" {action}.'))

        self.stdout.write(self.style.SUCCESS('Feature population completed successfully!'))
        
        
    """
    features_data = [
            # Base Package 1: Starter
            {
                "name": "Starter",
                #"price": {"one_time": 99.00, "recurring": 9.00},  # Package-level pricing
                "category": "Essentials",  # Changed from "Starter"
                "description": "Launch a basic site with essential features.",
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M10.5 6a7.5 7.5 0 1 0 7.5 7.5h-7.5V6Z" /></svg>',  # Circle (basic essentials)
                "features": [
                    {
                        "feature_name": "Mobile-Friendly Design",
                        "feature_description": "Ensure seamless usability across all devices.",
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
                    },
                    {"feature_name": "Google Maps Integration", "feature_description": "Showcase your location with embedded maps.", "feature_price": 0.00, "pricing_type": "included", "feature_order": 6}  # Added from old dataset
                ]
            },

            # Base Package 2: Pro
            {
                "name": "Pro",
                #"price": {"one_time": 249.00, "recurring": 19.00},
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M20.25 14.15v4.25c0 1.094-.787 2.036-1.872 2.18-2.087.277-4.216.42-6.378.42s-4.291-.143-6.378-.42c-1.085-.144-1.872-1.086-1.872-2.18v-4.25m16.5 0a2.18 2.18 0 0 0 .75-1.661V8.706c0-1.081-.768-2.015-1.837-2.175a48.114 48.114 0 0 0-3.413-.387m4.5 8.006c-.194.165-.42.295-.673.38A23.978 23.978 0 0 1 12 15.75c-2.648 0-5.195-.429-7.577-1.22a2.016 2.016 0 0 1-.673-.38m0 0A2.18 2.18 0 0 1 3 12.489V8.706c0-1.081.768-2.015 1.837-2.175a48.111 48.111 0 0 1 3.413-.387m7.5 0V5.25A2.25 2.25 0 0 0 13.5 3h-3A2.25 2.25 0 0 0 8.25 5.25V8.4" /></svg>',  # Briefcase (business)
                "category": "Business",
                "description": "Grow your site with tools for traffic and engagement.",
                "features": [
                    {
                        "feature_name": "SEO Boost",
                        "feature_description": "Boost visibility with optimized search rankings.",
                        "feature_price": 0.00,  # Included in package, no additional cost
                        "pricing_type": "included",
                        "feature_order": 1
                    },
                    {
                        "feature_name": "Easy CMS",
                        "feature_description": "Update your site effortlessly with a simple editor.",
                        "feature_price": 0.00,
                        "pricing_type": "included",
                        "feature_order": 2
                    },
                    {
                        "feature_name": "Social Sharing",
                        "feature_description": "Add share buttons and feeds to connect with visitors.",
                        "feature_price": 0.00,
                        "pricing_type": "included",
                        "feature_order": 3
                    },
                    {
                        "feature_name": "Analytics Plus",
                        "feature_description": "Get deeper insights with real-time visitor data.",
                        "feature_price": 0.00,
                        "pricing_type": "included",
                        "feature_order": 4
                    }
                ]
            },

            # Base Package 3: E-Commerce
            {
                "name": "E-Commerce",
                #"price": {"one_time": 499.00, "recurring": 49.00},
                "category": "E-Commerce",
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M2.25 3h1.386c.51 0 .955.343 1.087.835l.383 1.437M7.5 14.25a3 3 0 0 0-3 3h15.75m-12.75-3h11.218c1.121-2.3 2.1-4.684 2.924-7.138a60.114 60.114 0 0 0-16.536-1.84M7.5 14.25 5.106 5.272M6 20.25a.75.75 0 1 1-1.5 0 .75.75 0 0 1 1.5 0Zm12.75 0a.75.75 0 1 1-1.5 0 .75.75 0 0 1 1.5 0Z" /></svg>',  # Shopping cart (e-commerce)
                "description": "Run a powerful online store with core selling tools.",
                "features": [
                    {
                        "feature_name": "Payment Gateways",
                        "feature_description": "Accept payments via Stripe, PayPal, and more.",
                        "feature_price": 0.00,
                        "pricing_type": "included",
                        "feature_order": 1
                    },
                    {
                        "feature_name": "Product Dashboard",
                        "feature_description": "Manage your inventory with an easy-to-use system.",
                        "feature_price": 0.00,
                        "pricing_type": "included",
                        "feature_order": 2
                    },
                    {
                        "feature_name": "Coupons & Discounts",
                        "feature_description": "Offer deals to attract and retain customers.",
                        "feature_price": 0.00,
                        "pricing_type": "included",
                        "feature_order": 3
                    },
                    {"feature_name": "Inventory Management", "feature_description": "Keep track of stock levels and availability.", "feature_price": 0.00, "pricing_type": "included", "feature_order": 4}  # Added from old dataset
                ]
            },

            # Optional Upgrades
            {
                "name": "Optional Upgrades",
                "category": "Upgrades",
                "description": "Enhance your site with these optional features.",
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M9.53 16.122a3 3 0 0 0-5.78 1.128 2.25 2.25 0 0 1-2.4 2.245 4.5 4.5 0 0 0 8.4-2.245c0-.399-.078-.78-.22-1.128Zm0 0a15.998 15.998 0 0 0 3.388-1.62m-5.043-.025a15.994 15.994 0 0 0 1.622-3.395m3.42 3.42a15.995 15.995 0 0 0 4.764-4.648l3.876-5.814a1.151 1.151 0 0 0-1.597-1.597L14.146 6.32a15.996 15.996 0 0 0-4.649 4.763m3.42 3.42a6.776 6.776 0 0 0-3.42-3.42" /></svg>',  # Paintbrush (design)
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
                        "pricing_type": "recurring",
                        "feature_order": 6,
                        "category": "Performance",
                        "stripe_price_id": "price_speed_boost"  # Example, replace with actual ID
                    },
                    {
                        "feature_name": "Firewall Protection",
                        "feature_description": "Block hackers and malware with top-tier security.",
                        "feature_price": 15.00,
                        "pricing_type": "recurring",
                        "feature_order": 7,
                        "category": "Performance",
                        "stripe_price_id": "price_firewall_protection"
                    },
                    {
                        "feature_name": "CDN Speed",
                        "feature_description": "Deliver content quickly worldwide.",
                        "feature_price": 10.00,
                        "pricing_type": "recurring",
                        "feature_order": 8,
                        "category": "Performance",
                        "stripe_price_id": "price_cdn_speed"
                    },
                    {
                        "feature_name": "Daily Backups",
                        "feature_description": "Protect your data with automatic backups.",
                        "feature_price": 5.00,
                        "pricing_type": "recurring",
                        "feature_order": 9,
                        "category": "Performance",
                        "stripe_price_id": "price_daily_backups"
                    },

                    # Marketing Upgrades (Recurring)
                    {
                        "feature_name": "Email Campaigns",
                        "feature_description": "Send targeted emails to grow your audience.",
                        "feature_price": 10.00,
                        "pricing_type": "recurring",
                        "feature_order": 10,
                        "category": "Marketing",
                        "stripe_price_id": "price_email_campaigns"
                    },
                    {
                        "feature_name": "Sales Funnels",
                        "feature_description": "Turn visitors into buyers with guided paths.",
                        "feature_price": 15.00,
                        "pricing_type": "recurring",
                        "feature_order": 11,
                        "category": "Marketing",
                        "stripe_price_id": "price_sales_funnels"
                    },
                    {
                        "feature_name": "Retargeting Ads",
                        "feature_description": "Bring back visitors with smart ads.",
                        "feature_price": 15.00,
                        "pricing_type": "recurring",
                        "feature_order": 12,
                        "category": "Marketing",
                        "stripe_price_id": "price_retargeting_ads"
                    },
                    {
                        "feature_name": "AI Chatbot",
                        "feature_description": "Engage visitors 24/7 with an AI assistant.",
                        "feature_price": 10.00,
                        "pricing_type": "recurring",
                        "feature_order": 13,
                        "category": "Marketing",
                        "stripe_price_id": "price_ai_chatbot"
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
                        "category": "Support",
                        "stripe_price_id": "price_priority_support"
                    },
                    {
                        "feature_name": "Monthly Updates",
                        "feature_description": "Keep your site secure with regular patches.",
                        "feature_price": 5.00,
                        "pricing_type": "recurring",
                        "feature_order": 21,
                        "category": "Support",
                        "stripe_price_id": "price_monthly_updates"
                    },

                    # E-Commerce Upgrades (Mixed)
                    {
                        "feature_name": "Abandoned Cart Recovery",
                        "feature_description": "Recover lost sales with automated emails.",
                        "feature_price": 10.00,
                        "pricing_type": "recurring",
                        "feature_order": 22,
                        "category": "E-Commerce",
                        "stripe_price_id": "price_abandoned_cart_recovery"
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
                        "category": "E-Commerce"
                    },
                    # New Engagement Features
                    {"feature_name": "Interactive Polls & Surveys", "feature_description": "Gather valuable customer feedback.", "feature_price": 50.00, "pricing_type": "one-time", "feature_order": 25, "category": "Engagement"},
                    {"feature_name": "Gamification Elements", "feature_description": "Add rewards, points, and badges.", "feature_price": 75.00, "pricing_type": "one-time", "feature_order": 26, "category": "Engagement"},
                    {"feature_name": "Referral Rewards", "feature_description": "Encourage word-of-mouth marketing.", "feature_price": 10.00, "pricing_type": "recurring", "feature_order": 27, "category": "Engagement", "stripe_price_id": "price_referral_rewards"},
                    
                    # New Mobile Features
                    {"feature_name": "Progressive Web App (PWA)", "feature_description": "Enable offline functionality & push notifications.", "feature_price": 150.00, "pricing_type": "one-time", "feature_order": 28, "category": "Mobile"},
                    {"feature_name": "Push Notifications", "feature_description": "Send timely alerts and updates.", "feature_price": 100.00, "pricing_type": "one-time", "feature_order": 29, "category": "Mobile"},  # Already in new dataset, adjusted order
                    
                    # New Maintenance Features
                    {"feature_name": "User Training", "feature_description": "Learn how to manage and optimize your site.", "feature_price": 50.00, "pricing_type": "one-time", "feature_order": 30, "category": "Maintenance"},
                    {"feature_name": "Security Audits", "feature_description": "Regular checkups to prevent vulnerabilities.", "feature_price": 10.00, "pricing_type": "recurring", "feature_order": 31, "category": "Maintenance", "stripe_price_id": "price_security_audits"},
                    
                    # New Marketing Features
                    {"feature_name": "Affiliate Program Features", "feature_description": "Build and manage an affiliate program.", "feature_price": 15.00, "pricing_type": "recurring", "feature_order": 32, "category": "Marketing", "stripe_price_id": "price_affiliate_program"},
                    {"feature_name": "Social Proof Notifications", "feature_description": "Display real-time customer actions for credibility.", "feature_price": 10.00, "pricing_type": "recurring", "feature_order": 33, "category": "Marketing", "stripe_price_id": "price_social_proof"},
                ]
            }
        ]
    """