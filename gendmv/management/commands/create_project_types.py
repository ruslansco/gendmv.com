from django.core.management.base import BaseCommand
from django.db import transaction
from django.core.files.storage import default_storage
from ...models import ProjectType, ProjectFeature
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Populates the ProjectType model with predefined app types for the SaaS platform'

    # Constants for validation
    PREMIUM_PLANS = {'Pro', 'E-Commerce'}
    VALID_PLANS = {'Starter', 'Basic', 'Pro', 'E-Commerce'}

    def add_arguments(self, parser):
        parser.add_argument(
            '--types',
            nargs='+',
            help='List of project type slugs to create (e.g., professional-resume online-store). If omitted, all types are processed.'
        )

    def handle(self, *args, **options):
        # Placeholder for app_types_data (to be provided externally or imported)
        app_types_data = [
            # Personal Category
            {
                "name": "Professional Resume",
                "slug": "professional-resume",
                "description": "Create a sleek, modern resume website to highlight your career journey, experience, and professional achievements.",
                "use_case": "Ideal for job seekers and professionals looking to build an online presence and showcase their qualifications to potential employers or clients.",
                "category": "Personal",
                "order": 1,
                "default_plan": "Starter",
                "is_premium": False,
                "featured_image": "default_images/resume-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "Experience", "Education", "Skills", "Contact"],
                "suggested_features": ["Mobile-Friendly Design", "Basic Contact Form", "Analytics Starter"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z" /></svg>',
                "estimated_setup_time": 2,  # Hours
                "target_audience": ["Job Seekers", "Professionals"],
                "complexity": "Beginner",
                "keywords": ["resume", "cv", "career", "portfolio"],
                "version": "1.0",
            },
            {
                "name": "Creative Portfolio",
                "slug": "creative-portfolio",
                "description": "Showcase your creative work with a stylish and visual-first online portfolio.",
                "use_case": "Designed for artists, photographers, and designers who want to professionally present their visual projects and attract clients or collaborators.",
                "category": "Personal",
                "order": 2,
                "default_plan": "Basic",  # Changed from Starter for variety
                "is_premium": False,
                "featured_image": "default_images/portfolio-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "Gallery", "About", "Contact"],
                "suggested_features": ["Portfolio Showcase", "Mobile-Friendly Design", "Social Media Links"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M20.25 14.15v4.25c0 1.094-.787 2.036-1.872 2.18-2.087.277-4.216.42-6.378.42s-4.291-.143-6.378-.42c-1.085-.144-1.872-1.086-1.872-2.18v-4.25m16.5 0a2.18 2.18 0 0 0 .75-1.661V8.706c0-1.081-.768-2.015-1.837-2.175a48.114 48.114 0 0 0-3.413-.387m4.5 8.006c-.194.165-.42.295-.673.38A23.978 23.978 0 0 1 12 15.75c-2.648 0-5.195-.429-7.577-1.22a2.016 2.016 0 0 1-.673-.38m0 0A2.18 2.18 0 0 1 3 12.489V8.706c0-1.081.768-2.015 1.837-2.175a48.111 48.111 0 0 1 3.413-.387m7.5 0V5.25A2.25 2.25 0 0 0 13.5 3h-3a2.25 2.25 0 0 0-2.25 2.25v.894m7.5 0a48.667 48.667 0 0 0-7.5 0M12 12.75h.008v.008H12v-.008Z" /></svg>',
                "estimated_setup_time": 3,
                "target_audience": ["Artists", "Photographers", "Designers"],
                "complexity": "Intermediate",
                "keywords": ["portfolio", "art", "photography", "design"],
                "version": "1.0",
            },
            {
                "name": "Personal Blog",
                "slug": "personal-blog",
                "description": "Launch a personal blog to share stories, ideas, or expert insights in a clean, readable format.",
                "use_case": "Perfect for writers, influencers, or content creators looking to engage readers with thoughtful articles and build a following.",
                "category": "Personal",
                "order": 3,
                "default_plan": "Pro",
                "is_premium": True,
                "featured_image": "default_images/blog-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "Posts", "About", "Contact"],
                "suggested_features": ["Easy CMS", "Social Sharing", "SEO Boost"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M12 7.5h1.5m-1.5 3h1.5m-7.5 3h7.5m-7.5 3h7.5m3-9h3.375c.621 0 1.125.504 1.125 1.125V18a2.25 2.25 0 0 1-2.25 2.25M16.5 7.5V18a2.25 2.25 0 0 0 2.25 2.25M16.5 7.5V4.875c0-.621-.504-1.125-1.125-1.125H4.125C3.504 3.75 3 4.254 3 4.875V18a2.25 2.25 0 0 0 2.25 2.25h13.5M6 7.5h3v3H6v-3Z" /></svg>',
                "estimated_setup_time": 4,
                "target_audience": ["Writers", "Influencers", "Experts"],
                "complexity": "Intermediate",
                "keywords": ["blog", "writing", "content", "articles"],
                "version": "1.0",
            },

            # Business Category
            {
                "name": "Business Website",
                "slug": "business-website",
                "description": "Establish your brand online with a polished, responsive website for your business.",
                "use_case": "Ideal for startups, freelancers, or service providers who want to generate leads, share offerings, and boost credibility online.",
                "category": "Business",
                "order": 4,
                "default_plan": "Pro",
                "is_premium": True,
                "featured_image": "default_images/business-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "Services", "Team", "Contact"],
                "suggested_features": ["SEO Boost", "Basic Contact Form", "Google Maps Integration"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="m20.893 13.393-1.135-1.135a2.252 2.252 0 0 1-.421-.585l-1.08-2.16a.414.414 0 0 0-.663-.107.827.827 0 0 1-.812.21l-1.273-.363a.89.89 0 0 0-.738 1.595l.587.39c.59.395.674 1.23.172 1.732l-.2.2c-.212.212-.33.498-.33.796v.41c0 .409-.11.809-.32 1.158l-1.315 2.191a2.11 2.11 0 0 1-1.81 1.025 1.055 1.055 0 0 1-1.055-1.055v-1.172c0-.92-.56-1.747-1.414-2.089l-.655-.261a2.25 2.25 0 0 1-1.383-2.46l.007-.042a2.25 2.25 0 0 1 .29-.787l.09-.15a2.25 2.25 0 0 1 2.37-1.048l1.178.236a1.125 1.125 0 0 0 1.302-.795l.208-.73a1.125 1.125 0 0 0-.578-1.315l-.665-.332-.091.091a2.25 2.25 0 0 1-1.591.659h-.18c-.249 0-.487.1-.662.274a.931.931 0 0 1-1.458-1.137l1.411-2.353a2.25 2.25 0 0 0 .286-.76m11.928 9.869A9 9 0 0 0 8.965 3.525m11.928 9.868A9 9 0 1 1 8.965 3.525" /></svg>',
                "estimated_setup_time": 5,
                "target_audience": ["Startups", "Freelancers", "Local Businesses"],
                "complexity": "Intermediate",
                "keywords": ["business", "services", "clients", "website"],
                "version": "1.0",
            },
            {
                "name": "News Hub",
                "slug": "news-hub",
                "description": "Build a dynamic news portal to manage, categorize, and publish editorial content.",
                "use_case": "Great for media outlets, journalists, or publishers who need a structured system to distribute news and stories to a broad audience.",
                "category": "Business",
                "order": 5,
                "default_plan": "Pro",
                "is_premium": True,
                "featured_image": "default_images/news-portal-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "Articles", "Categories", "Contact"],
                "suggested_features": ["Easy CMS", "Analytics Plus", "Social Sharing"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M12 7.5h1.5m-1.5 3h1.5m-7.5 3h7.5m-7.5 3h7.5m3-9h3.375c.621 0 1.125.504 1.125 1.125V18a2.25 2.25 0 0 1-2.25 2.25M16.5 7.5V18a2.25 2.25 0 0 0 2.25 2.25M16.5 7.5V4.875c0-.621-.504-1.125-1.125-1.125H4.125C3.504 3.75 3 4.254 3 4.875V18a2.25 2.25 0 0 0 2.25 2.25h13.5M6 7.5h3v3H6v-3Z" /></svg>',
                "estimated_setup_time": 6,
                "target_audience": ["Journalists", "Media Outlets", "Publishers"],
                "complexity": "Intermediate",
                "keywords": ["news", "articles", "media", "publishing"],
                "version": "1.0",
            },
            {
                "name": "Landing Page",
                "slug": "landing-page",
                "description": "Create a high-conversion landing page to promote a campaign, service, or event.",
                "use_case": "Best for marketers, startups, or campaign teams aiming to drive sign-ups, sales, or awareness from targeted traffic.",
                "category": "Business",
                "order": 6,
                "default_plan": "Pro",
                "is_premium": True,
                "featured_image": "default_images/landing-page-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home"],
                "suggested_features": ["Smart Forms", "SEO Boost", "Animation Effects"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M3.75 3v11.25A2.25 2.25 0 0 0 6 16.5h2.25M3.75 3h-1.5m1.5 0h16.5m0 0h1.5m-1.5 0v11.25A2.25 2.25 0 0 1 18 16.5h-2.25m-7.5 0h7.5m-7.5 0-1 3m8.5-3 1 3m0 0 .5 1.5m-.5-1.5h-9.5m0 0-.5 1.5M9 11.25V14h6v-2.75m-6-3h6" /></svg>',
                "estimated_setup_time": 3,
                "target_audience": ["Marketers", "Entrepreneurs", "Campaign Managers"],
                "complexity": "Beginner",
                "keywords": ["landing page", "leads", "campaign", "conversion"],
                "version": "1.0",
            },

            # E-Commerce Category
            {
                "name": "Online Store",
                "slug": "online-store",
                "description": "Launch a full-featured e-commerce website to sell physical products.",
                "use_case": "Ideal for retailers, small businesses, or entrepreneurs who want to sell products online with payment integration, inventory, and promotions.",
                "category": "E-Commerce",
                "order": 7,
                "default_plan": "E-Commerce",
                "is_premium": True,
                "featured_image": "default_images/ecommerce-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "Shop", "Cart", "Checkout", "Contact"],  # Fixed duplicate
                "suggested_features": ["Payment Gateways", "Product Dashboard", "Coupons & Discounts"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M2.25 3h1.386c.51 0 .955.343 1.087.835l.383 1.437M7.5 14.25a3 3 0 0 0-3 3h15.75m-12.75-3h11.218c1.121-2.3 2.1-4.684 2.924-7.138a60.114 60.114 0 0 0-16.536-1.84M7.5 14.25 5.106 5.272M6 20.25a.75.75 0 1 1-1.5 0 .75.75 0 0 1 1.5 0Zm12.75 0a.75.75 0 1 1-1.5 0 .75.75 0 0 1 1.5 0Z" /></svg>',
                "estimated_setup_time": 8,
                "target_audience": ["Retailers", "Entrepreneurs"],
                "complexity": "Advanced",
                "keywords": ["ecommerce", "retail", "shopping", "online sales"],
                "version": "1.0",
            },
            {
                "name": "Digital Downloads",
                "slug": "digital-downloads",
                "description": "Sell and securely deliver downloadable digital products.",
                "use_case": "Perfect for authors, musicians, developers, or creatives offering e-books, software, music, or templates online.",
                "category": "E-Commerce",
                "order": 8,
                "default_plan": "E-Commerce",
                "is_premium": True,
                "featured_image": "default_images/digital-downloads-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "Products", "Download", "Contact"],
                "suggested_features": ["Payment Gateways", "Product Dashboard", "SSL Security"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="m9 13.5 3 3m0 0 3-3m-3 3v-6m1.06-4.19-2.12-2.12a1.5 1.5 0 0 0-1.061-.44H4.5A2.25 2.25 0 0 0 2.25 6v12a2.25 2.25 0 0 0 2.25 2.25h15A2.25 2.25 0 0 0 21.75 18V9a2.25 2.25 0 0 0-2.25-2.25h-5.379a1.5 1.5 0 0 1-1.06-.44Z" /></svg>',
                "estimated_setup_time": 7,
                "target_audience": ["Authors", "Musicians", "Developers"],
                "complexity": "Advanced",
                "keywords": ["digital", "downloads", "ebooks", "software"],
                "version": "1.0",
            },

            # Advanced Category
            {
                "name": "Booking System",
                "slug": "booking-system",
                "description": "Offer clients an intuitive booking experience with real-time scheduling.",
                "use_case": "Great for salons, consultants, and service providers who need to automate appointment bookings, manage availability, and accept payments.",
                "category": "Advanced",
                "order": 9,
                "default_plan": "E-Commerce",  # Consider a dedicated "Advanced" plan in the future
                "is_premium": True,
                "featured_image": "default_images/booking-system-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "Booking", "Services", "Contact"],
                "suggested_features": ["API Connections", "Smart Forms", "Payment Gateways"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M6.75 3v2.25M17.25 3v2.25M3 18.75V7.5a2.25 2.25 0 0 1 2.25-2.25h13.5A2.25 2.25 0 0 1 21 7.5v11.25m-18 0A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75m-18 0v-7.5A2.25 2.25 0 0 1 5.25 9h13.5A2.25 2.25 0 0 1 21 11.25v7.5m-9-6h.008v.008H12v-.008ZM12 15h.008v.008H12V15Zm0 2.25h.008v.008H12v-.008ZM9.75 15h.008v.008H9.75V15Zm0 2.25h.008v.008H9.75v-.008ZM7.5 15h.008v.008H7.5V15Zm0 2.25h.008v.008H7.5v-.008Zm6.75-4.5h.008v.008h-.008v-.008Zm0 2.25h.008v.008h-.008V15Zm0 2.25h.008v.008h-.008v-.008Zm2.25-4.5h.008v.008H16.5v-.008Zm0 2.25h.008v.008H16.5V15Z" /></svg>',
                "estimated_setup_time": 10,
                "target_audience": ["Service Providers", "Consultants", "Salons"],
                "complexity": "Advanced",
                "keywords": ["booking", "appointments", "scheduling", "reservations"],
                "version": "1.0",
            },
        ]

        # Filter by slugs if --types argument is provided
        if options['types']:
            app_types_data = [d for d in app_types_data if d['slug'] in options['types']]
            if not app_types_data:
                self.stdout.write(self.style.ERROR('No matching project types found for provided slugs.'))
                return

        # Check for required ProjectFeature dependency
        if not ProjectFeature.objects.exists():
            self.stdout.write(self.style.ERROR('No features found. Run "create_features" first.'))
            return

        with transaction.atomic():
            for app_type_data in app_types_data:
                try:
                    # Validate default_plan
                    default_plan = app_type_data.get('default_plan', 'Starter')
                    if default_plan not in self.VALID_PLANS:
                        self.stdout.write(self.style.ERROR(f"Invalid default_plan '{default_plan}' for '{app_type_data['name']}'"))
                        continue

                    # Determine is_premium based on default_plan
                    is_premium = app_type_data.get('is_premium', default_plan in self.PREMIUM_PLANS)

                    # Validate image path
                    image_path = app_type_data.get('featured_image', '')
                    if image_path and not default_storage.exists(image_path):
                        self.stdout.write(self.style.WARNING(f"Image '{image_path}' not found for '{app_type_data['name']}'"))

                    # Create or update ProjectType
                    project_type, created = ProjectType.objects.update_or_create(
                        slug=app_type_data['slug'],
                        defaults={
                            'name': app_type_data['name'],
                            'description': app_type_data['description'],
                            'use_case': app_type_data['use_case'],
                            'category': app_type_data['category'],
                            'order': app_type_data.get('order', 0),
                            'default_plan': default_plan,
                            'featured_image': image_path,
                            'is_active': app_type_data.get('is_active', True),
                            'compatible_pages': app_type_data.get('compatible_pages', []),
                            'icon': app_type_data.get('icon', ''),
                            'is_premium': is_premium,
                            # New metadata fields (assumes model supports them)
                            'estimated_setup_time': app_type_data.get('estimated_setup_time'),
                            'target_audience': app_type_data.get('target_audience', []),
                            'complexity': app_type_data.get('complexity', 'Beginner'),
                            'keywords': app_type_data.get('keywords', []),
                            'version': app_type_data.get('version', '1.0'),
                        }
                    )

                    # Link suggested features
                    if 'suggested_features' in app_type_data:
                        features = ProjectFeature.objects.filter(name__in=app_type_data['suggested_features'])
                        project_type.suggested_features.set(features)
                        if features.count() != len(app_type_data['suggested_features']):
                            missing = set(app_type_data['suggested_features']) - set(features.values_list('name', flat=True))
                            self.stdout.write(self.style.WARNING(f"Missing features for {app_type_data['name']}: {missing}"))

                    action = "created" if created else "updated"
                    self.stdout.write(self.style.SUCCESS(f'App Type "{app_type_data["name"]}" {action}.'))
                except KeyError as e:
                    logger.error(f"Missing required field {str(e)} in '{app_type_data.get('name', 'unknown')}'", exc_info=True)
                    self.stdout.write(self.style.ERROR(f"Failed to process '{app_type_data.get('name', 'unknown')}': Missing field {str(e)}"))
                except Exception as e:
                    logger.error(f"Error processing '{app_type_data.get('name', 'unknown')}': {str(e)}", exc_info=True)
                    self.stdout.write(self.style.ERROR(f"Failed to process '{app_type_data.get('name', 'unknown')}': {str(e)}"))

        self.stdout.write(self.style.SUCCESS('App Type population completed successfully!'))
        