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
        # Streamlined app types data - focused on core website needs
        app_types_data = [
            # Core Website Types - Simplified for better UX
            {
                "name": "Business Website",
                "slug": "business-website",
                "description": "Professional business website to showcase your services, build credibility, and attract customers.",
                "use_case": "Perfect for service providers, consultants, agencies, and local businesses who want to establish a strong online presence and generate leads.",
                "category": "Business",
                "order": 1,
                "default_plan": "Pro",
                "is_premium": True,
                "featured_image": "default_images/business-website-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "About", "Services", "Team", "Contact"],
                "suggested_features": ["SEO Optimization", "Contact Form", "Google Maps", "Customer Testimonials", "Team Profiles", "Service Listings"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M2.25 21h19.5m-18-18v18m2.25-18v18m13.5-18v18m2.25-18v18M6.75 6.75h.75m-.75 3h.75m-.75 3h.75m3-6h.75m-.75 3h.75m-.75 3h.75M6.75 21v-3.375c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125V21M3 3h12m-.75 4.5H21m-3.75 3.75h.75m-.75 3h.75m-.75 3h.75m-3.75-16.5h3.75A2.25 2.25 0 0 1 21 3v18m-180 0h-.75m-.75-3h.75m-.75-3h.75m-.75-3h.75m3-6h.75m-.75 3h.75m-.75 3h.75" /></svg>',
                "estimated_setup_time": 4,
                "target_audience": ["Service Providers", "Consultants", "Local Businesses", "Agencies"],
                "complexity": "Intermediate",
                "keywords": ["business", "services", "professional", "company"],
                "version": "2.0",
            },
            {
                "name": "E-commerce Store",
                "slug": "e-commerce-store",
                "description": "Complete online store with product catalog, shopping cart, and secure checkout to sell your products.",
                "use_case": "Ideal for retailers, product creators, and entrepreneurs who want to sell physical or digital products online with full e-commerce functionality.",
                "category": "E-Commerce",
                "order": 2,
                "default_plan": "E-Commerce",
                "is_premium": True,
                "featured_image": "default_images/ecommerce-store-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "Shop", "Product", "Cart", "Checkout", "Account"],
                "suggested_features": ["Online Store Setup", "Product Catalog", "Shopping Cart", "Payment Processing", "Order Processing", "Inventory Management"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M2.25 3h1.386c.51 0 .955.343 1.087.835l.383 1.437M7.5 14.25a3 3 0 0 0-3 3h15.75m-12.75-3h11.218c1.121-2.3 2.1-4.684 2.924-7.138a60.114 60.114 0 0 0-16.536-1.84M7.5 14.25 5.106 5.272M6 20.25a.75.75 0 1 1-1.5 0 .75.75 0 0 1 1.5 0Zm12.75 0a.75.75 0 1 1-1.5 0 .75.75 0 0 1 1.5 0Z" /></svg>',
                "estimated_setup_time": 6,
                "target_audience": ["Retailers", "Product Creators", "Entrepreneurs"],
                "complexity": "Advanced",
                "keywords": ["ecommerce", "store", "shopping", "products", "sales"],
                "version": "2.0",
            },
            {
                "name": "Portfolio/Agency",
                "slug": "portfolio-agency",
                "description": "Stunning visual portfolio to showcase your work, projects, and creative services with style.",
                "use_case": "Perfect for designers, photographers, artists, creative agencies, and freelancers who need to display their work and attract new clients.",
                "category": "Creative",
                "order": 3,
                "default_plan": "Pro",
                "is_premium": True,
                "featured_image": "default_images/portfolio-agency-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "Portfolio", "About", "Services", "Contact"],
                "suggested_features": ["Portfolio Showcase", "Photo Gallery", "Customer Testimonials", "Contact Form", "Video Backgrounds", "Team Profiles"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M20.25 14.15v4.25c0 1.094-.787 2.036-1.872 2.18-2.087.277-4.216.42-6.378.42s-4.291-.143-6.378-.42c-1.085-.144-1.872-1.086-1.872-2.18v-4.25m16.5 0a2.18 2.18 0 0 0 .75-1.661V8.706c0-1.081-.768-2.015-1.837-2.175a48.114 48.114 0 0 0-3.413-.387m4.5 8.006c-.194.165-.42.295-.673.38A23.978 23.978 0 0 1 12 15.75c-2.648 0-5.195-.429-7.577-1.22a2.016 2.016 0 0 1-.673-.38m0 0A2.18 2.18 0 0 1 3 12.489V8.706c0-1.081.768-2.015 1.837-2.175a48.111 48.111 0 0 1 3.413-.387m7.5 0V5.25A2.25 2.25 0 0 0 13.5 3h-3a2.25 2.25 0 0 0-2.25 2.25v.894m7.5 0a48.667 48.667 0 0 0-7.5 0M12 12.75h.008v.008H12v-.008Z" /></svg>',
                "estimated_setup_time": 4,
                "target_audience": ["Designers", "Photographers", "Artists", "Creative Agencies"],
                "complexity": "Intermediate",
                "keywords": ["portfolio", "creative", "design", "photography", "agency"],
                "version": "2.0",
            },
            {
                "name": "Blog/Content Site",
                "slug": "blog-content-site",
                "description": "Engaging blog platform to share your thoughts, expertise, and stories with your audience.",
                "use_case": "Great for writers, thought leaders, content creators, and businesses who want to publish articles, build an audience, and share valuable insights.",
                "category": "Content",
                "order": 4,
                "default_plan": "Basic",
                "is_premium": False,
                "featured_image": "default_images/blog-content-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "Blog", "About", "Categories", "Contact"],
                "suggested_features": ["Blog Integration", "SEO Optimization", "Newsletter Signup", "Social Media Feed", "Customer Reviews", "FAQ Section"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M12 7.5h1.5m-1.5 3h1.5m-7.5 3h7.5m-7.5 3h7.5m3-9h3.375c.621 0 1.125.504 1.125 1.125V18a2.25 2.25 0 0 1-2.25 2.25M16.5 7.5V18a2.25 2.25 0 0 0 2.25 2.25M16.5 7.5V4.875c0-.621-.504-1.125-1.125-1.125H4.125C3.504 3.75 3 4.254 3 4.875V18a2.25 2.25 0 0 0 2.25 2.25h13.5M6 7.5h3v3H6v-3Z" /></svg>',
                "estimated_setup_time": 3,
                "target_audience": ["Writers", "Content Creators", "Thought Leaders", "Businesses"],
                "complexity": "Beginner",
                "keywords": ["blog", "content", "writing", "articles", "publishing"],
                "version": "2.0",
            },
            {
                "name": "Restaurant/Local Business",
                "slug": "restaurant-local-business",
                "description": "Local business website with menus, location info, hours, and online ordering capabilities.",
                "use_case": "Designed for restaurants, cafes, salons, gyms, and local service businesses that need to showcase offerings and connect with their community.",
                "category": "Local",
                "order": 5,
                "default_plan": "Pro",
                "is_premium": True,
                "featured_image": "default_images/restaurant-local-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "Menu", "Location", "About", "Contact", "Order"],
                "suggested_features": ["Menu Display", "Online Ordering", "Location Maps", "Business Hours", "Customer Reviews", "WhatsApp Integration"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M13.5 21v-7.5a.75.75 0 0 1 .75-.75h3a.75.75 0 0 1 .75.75V21m-4.5 0H2.36m11.14 0H18m0 0h3.64m-1.39 0V9.349M3.75 21V9.349m0 0a3.001 3.001 0 0 0 3.75-.615A2.993 2.993 0 0 0 9.75 9.75c.896 0 1.7-.393 2.25-1.016a2.993 2.993 0 0 0 2.25 1.016c.896 0 1.7-.393 2.25-1.016a3.001 3.001 0 0 0 3.75.615m-16.5 0a3.001 3.001 0 0 1-.621-4.72L4.318 3.44A1.5 1.5 0 0 1 5.378 3h13.243a1.5 1.5 0 0 1 1.06.44l1.19 1.189a3 3 0 0 1-.621 4.72m-13.5 8.65h3.75a.75.75 0 0 0 .75-.75V13.5a.75.75 0 0 0-.75-.75H6.75a.75.75 0 0 0-.75.75v7.5c0 .414.336.75.75.75Z" /></svg>',
                "estimated_setup_time": 4,
                "target_audience": ["Restaurants", "Cafes", "Local Services", "Small Businesses"],
                "complexity": "Intermediate",
                "keywords": ["restaurant", "local", "menu", "location", "business"],
                "version": "2.0",
            },
            {
                "name": "Other",
                "slug": "other-custom",
                "description": "Custom website solution tailored to your unique business needs and requirements.",
                "use_case": "For specialized businesses or unique requirements that don't fit standard categories. We'll work with you to create a custom solution.",
                "category": "Custom",
                "order": 6,
                "default_plan": "Pro",
                "is_premium": True,
                "featured_image": "default_images/custom-other-category-image.png",
                "is_active": True,
                "compatible_pages": ["Home", "About", "Services", "Contact"],
                "suggested_features": ["Professional Templates", "Contact Form", "SEO Optimization", "Custom Page Layouts", "Live Chat Support", "Website Analytics"],
                "icon": '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" class="m-auto h-6 w-6 text-gray-700 dark:text-white"><path stroke-linecap="round" stroke-linejoin="round" d="M9.594 3.94c.09-.542.56-.94 1.11-.94h2.593c.55 0 1.02.398 1.11.94l.213 1.281c.063.374.313.686.645.87.074.04.147.083.22.127.325.196.72.257 1.075.124l1.217-.456a1.125 1.125 0 0 1 1.37.49l1.296 2.247a1.125 1.125 0 0 1-.26 1.431l-1.003.827c-.293.241-.438.613-.43.992a6.759 6.759 0 0 1 0 .255c-.008.378.137.75.43.991l1.004.827c.424.35.534.955.26 1.43l-1.298 2.247a1.125 1.125 0 0 1-1.369.491l-1.217-.456c-.355-.133-.75-.072-1.076.124a6.57 6.57 0 0 1-.22.128c-.331.183-.581.495-.644.869l-.213 1.281c-.09.543-.56.94-1.11.94h-2.594c-.55 0-1.019-.398-1.11-.94l-.213-1.281c-.062-.374-.312-.686-.644-.87a6.52 6.52 0 0 1-.22-.127c-.325-.196-.72-.257-1.076-.124l-1.217.456a1.125 1.125 0 0 1-1.369-.49l-1.297-2.247a1.125 1.125 0 0 1 .26-1.431l1.004-.827c.292-.24.437-.613.43-.991a6.932 6.932 0 0 1 0-.255c.007-.38-.138-.751-.43-.992l-1.004-.827a1.125 1.125 0 0 1-.26-1.43l1.297-2.247a1.125 1.125 0 0 1 1.37-.491l1.216.456c.356.133.751.072 1.076-.124.072-.044.146-.086.22-.128.332-.183.582-.495.644-.869l.214-1.28Z" /><path stroke-linecap="round" stroke-linejoin="round" d="M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z" /></svg>',
                "estimated_setup_time": 8,
                "target_audience": ["Specialized Businesses", "Unique Requirements"],
                "complexity": "Advanced",
                "keywords": ["custom", "specialized", "unique", "tailored"],
                "version": "2.0",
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
        