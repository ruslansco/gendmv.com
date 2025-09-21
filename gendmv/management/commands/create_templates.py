import uuid
import os
from django.conf import settings
from django.core.management.base import BaseCommand
from ...models import Template, TemplateCategory

class Command(BaseCommand):
    help = 'Populate the Template table with initial data from HTML files in media/HTML.'

    def handle(self, *args, **kwargs):
        # Define paths
        #templates_root = os.path.join(settings.MEDIA_ROOT, "html_templates", "src")
        image_folder_path = os.path.join(settings.MEDIA_ROOT, "default_images/templates/featured_images")
        available_images = set(os.listdir(image_folder_path)) if os.path.exists(image_folder_path) else set()

        # Check if the templates directory exists
        #if not os.path.exists(templates_root):
        #    self.stderr.write(self.style.ERROR(f"Templates directory not found at {templates_root}"))
        #    return

        templates_data = [
            {"name": "Cafe", "description": "A modern and cozy cafe template with a welcoming design.", "featured_image": "default_images/templates/featured_images/cafe.png", "html_file": "index-cafe.html"},
            {"name": "Customer", "description": "A customer-focused template ideal for service-oriented businesses.", "featured_image": "default_images/templates/featured_images/customer.png", "html_file": "index-service.html"},
            {"name": "Hospital", "description": "A clean and professional hospital template suitable for healthcare institutions.", "featured_image": "default_images/templates/featured_images/hospital.png", "html_file": "index-hospital.html"},
            {"name": "About", "description": "A versatile about page template to introduce your company or organization.", "featured_image": "default_images/templates/featured_images/about.png", "html_file": "page-aboutus.html"},
            {"name": "Charity", "description": "A heartwarming charity template to showcase non-profit initiatives.", "featured_image": "default_images/templates/featured_images/charity.png", "html_file": "index-charity.html"},
            {"name": "Digital", "description": "A sleek digital template for showcasing tech-related services and products.", "featured_image": "default_images/templates/featured_images/digital.png", "html_file": "index-digital-agency.html"},
            {"name": "Hosting", "description": "A reliable hosting template designed for web hosting services.", "featured_image": "default_images/templates/featured_images/hosting.png", "html_file": "index-hosting.html"},
            {"name": "App", "description": "A dynamic app template perfect for showcasing mobile or web applications.", "featured_image": "default_images/templates/featured_images/app.png", "html_file": "index-apps.html"},
            {"name": "Client", "description": "A professional client template to highlight client testimonials and projects.", "featured_image": "default_images/templates/featured_images/client.png", "html_file": "page-testimonial.html"},
            {"name": "Company", "description": "A corporate company template suitable for business presentations.", "featured_image": "default_images/templates/featured_images/company.png", "html_file": "index-corporate.html"},
            {"name": "Construction", "description": "A robust construction template for showcasing construction projects and services.", "featured_image": "default_images/templates/featured_images/construction.png", "html_file": "index-construction.html"},
            {"name": "Consulting", "description": "A strategic consulting template ideal for consulting firms.", "featured_image": "default_images/templates/featured_images/consulting.png", "html_file": "index-consulting.html"},
            {"name": "Course", "description": "An educational course template for online learning platforms.", "featured_image": "default_images/templates/featured_images/course.png", "html_file": "index-course.html"},
            {"name": "Crypto", "description": "A futuristic crypto template designed for cryptocurrency platforms.", "featured_image": "default_images/templates/featured_images/crypto.png", "html_file": "index-crypto.html"},
            {"name": "Cowork", "description": "A collaborative coworking space template to promote shared office spaces.", "featured_image": "default_images/templates/featured_images/cowork.png", "html_file": "index-coworking.html"},
            {"name": "Food", "description": "A delicious food template perfect for restaurants and cafes.", "featured_image": "default_images/templates/featured_images/food-blog.png", "html_file": "index-food-blog.html"},
            {"name": "Furniture", "description": "A stylish furniture template for showcasing home and office furniture.", "featured_image": "default_images/templates/featured_images/furniture.png", "html_file": "index-furniture.html"},
            {"name": "Gym", "description": "A high-energy gym template designed for fitness centers and gyms.", "featured_image": "default_images/templates/featured_images/gym.jpg", "html_file": "index-gym.html"},
            {"name": "Hotel", "description": "A luxurious hotel template ideal for hospitality businesses.", "featured_image": "default_images/templates/featured_images/hotel.jpg", "html_file": "index-hotel.html"},

            {"name": "IT", "description": "An innovative IT template for tech companies and startups.", "featured_image": "default_images/templates/featured_images/it.jpg", "html_file": "index-it-solution.html"},
            {"name": "Job", "description": "A professional job template designed for job boards and HR agencies.", "featured_image": "default_images/templates/featured_images/job.jpg", "html_file": "index-job.html"},
            {"name": "Law", "description": "A trustworthy law template suitable for legal practices and law firms.", "featured_image": "default_images/templates/featured_images/law.png", "html_file": "index-law.html"},
            {"name": "Marketing", "description": "A creative marketing template for promoting marketing services.", "featured_image": "default_images/templates/featured_images/marketing.jpg", "html_file": "index-marketing.html"},
            {"name": "NFT", "description": "A modern NFT template for showcasing non-fungible tokens.", "featured_image": "default_images/templates/featured_images/nft.png", "html_file": "index-nft.html"},
            {"name": "Personal", "description": "A personal portfolio template to highlight individual achievements.", "featured_image": "default_images/templates/featured_images/personal.jpg", "html_file": "index-personal.html"},
            {"name": "Photography", "description": "A stunning photography template for showcasing photographic works.", "featured_image": "default_images/templates/featured_images/photography.jpg", "html_file": "index-photography.html"},
            {"name": "Portfolio", "description": "A versatile portfolio template to display various projects.", "featured_image": "default_images/templates/featured_images/portfolio.png", "html_file": "index-portfolio.html"},
            {"name": "Real", "description": "A realistic real estate template for showcasing property listings.", "featured_image": "default_images/templates/featured_images/real.png", "html_file": "index-real-estate.html"},
            {"name": "SaaS", "description": "A sleek SaaS template designed for software as a service companies.", "featured_image": "default_images/templates/featured_images/saas.jpg", "html_file": "index-saas.html"},
            {"name": "Spa", "description": "A relaxing spa template ideal for wellness and beauty services.", "featured_image": "default_images/templates/featured_images/spa.png", "html_file": "index-spa.html"},
            {"name": "Startup", "description": "An innovative startup template for emerging businesses.", "featured_image": "default_images/templates/featured_images/startup.jpg", "html_file": "index-startup.html"},
            {"name": "Studio", "description": "A creative studio template for design and art studios.", "featured_image": "default_images/templates/featured_images/studio.png", "html_file": "index-studio.html"},
            {"name": "Utility", "description": "A practical utility template for showcasing utility services.", "featured_image": "default_images/templates/featured_images/utility.png", "html_file": "index-service.html"},  # Assuming "Utility" fits a service theme
            {"name": "Yoga", "description": "A calming yoga template perfect for yoga studios and instructors.", "featured_image": "default_images/templates/featured_images/yoga.png", "html_file": "index-yoga.html"},
            {"name": "Accountant", "description": "A professional template for accounting firms and financial advisors.", "featured_image": "default_images/templates/featured_images/accountant.png", "html_file": "index-business.html"},  # No exact match, using a business theme
            {"name": "Artist", "description": "An artistic template for showcasing creative works and portfolios.", "featured_image": "default_images/templates/featured_images/artist.png", "html_file": "portfolio-creative-four.html"},  # Creative portfolio variant
            {"name": "Music School", "description": "A vibrant template for music schools and academies.", "featured_image": "default_images/templates/featured_images/music-school.png", "html_file": "index-course.html"},  # Using course as a proxy
            {"name": "Auto Repair Shop", "description": "A practical template for auto repair shops and garages.", "featured_image": "default_images/templates/featured_images/auto-repair-shop.png", "html_file": "index-service.html"},  # Service theme
            {"name": "Beauty Salon", "description": "An elegant template for beauty salons and spas.", "featured_image": "default_images/templates/featured_images/beauty-salon.png", "html_file": "index-spa.html"},  # Spa as a close match
            {"name": "Lawyer", "description": "A classic template for lawyers and legal professionals.", "featured_image": "default_images/templates/featured_images/lawyer.png", "html_file": "index-law.html"},  # Same as "Law"
            {"name": "Wedding Planner", "description": "An exquisite template for wedding planning services.", "featured_image": "default_images/templates/featured_images/wedding-planner.png", "html_file": "index-event.html"},  # Event as a proxy
            {"name": "Writer", "description": "A stylish template for writers and bloggers.", "featured_image": "default_images/templates/featured_images/writer.png", "html_file": "index-blog.html"},  # Blog theme
            {"name": "Auto Detailing", "description": "A sleek template for auto detailing services and garages.", "featured_image": "default_images/templates/featured_images/auto-detailing.png", "html_file": "index-service.html"},  # Service theme
            {"name": "Car Dealer", "description": "A dynamic template for car dealerships showcasing vehicle inventory.", "featured_image": "default_images/templates/featured_images/car-dealer.png", "html_file": "index-shop.html"},  # Shop as a proxy
            {"name": "Cleaning Service", "description": "A clean and modern template ideal for cleaning businesses.", "featured_image": "default_images/templates/featured_images/cleaning-service.png", "html_file": "index-service.html"},  # Service theme
            {"name": "Dentist", "description": "A professional dental clinic template designed for healthcare providers.", "featured_image": "default_images/templates/featured_images/dentist.png", "html_file": "index-hospital.html"},  # Hospital as a healthcare proxy
            {"name": "Law Firm", "description": "A classic and elegant template for law firms and attorneys.", "featured_image": "default_images/templates/featured_images/law-firm.png", "html_file": "index-law.html"},  # Same as "Law"
            {"name": "Home Services", "description": "A practical template designed for home improvement and repair services.", "featured_image": "default_images/templates/featured_images/home-services.png", "html_file": "index-service.html"},  # Service theme
        ]

        # WordPress Templates (Free)
        wordpress_templates_data = [
            # Business & Corporate
            {"name": "Business Pro", "description": "Professional business template with modern design and corporate features.", "featured_image": "default_images/templates/featured_images/wordpress/business-pro.png", "html_file": "business-pro", "is_premium": False},
            {"name": "Corporate Plus", "description": "Clean corporate template perfect for established businesses and consultancies.", "featured_image": "default_images/templates/featured_images/wordpress/corporate-plus.png", "html_file": "corporate-plus", "is_premium": False},
            {"name": "Agency Hub", "description": "Creative agency template with portfolio showcase and team sections.", "featured_image": "default_images/templates/featured_images/wordpress/agency-hub.png", "html_file": "agency-hub", "is_premium": False},
            {"name": "Consulting Expert", "description": "Professional consulting template with service listings and contact forms.", "featured_image": "default_images/templates/featured_images/wordpress/consulting-expert.png", "html_file": "consulting-expert", "is_premium": False},
            
            # E-commerce & Shop
            {"name": "Shop Master", "description": "Complete e-commerce template with product catalog and shopping cart.", "featured_image": "default_images/templates/featured_images/wordpress/shop-master.png", "html_file": "shop-master", "is_premium": False},
            {"name": "Online Store", "description": "Modern online store template with WooCommerce integration.", "featured_image": "default_images/templates/featured_images/wordpress/online-store.png", "html_file": "online-store", "is_premium": False},
            {"name": "Fashion Boutique", "description": "Elegant fashion store template with image galleries and product showcase.", "featured_image": "default_images/templates/featured_images/wordpress/fashion-boutique.png", "html_file": "fashion-boutique", "is_premium": False},
            
            # Blog & News
            {"name": "Blog Central", "description": "Feature-rich blog template with multiple post formats and widgets.", "featured_image": "default_images/templates/featured_images/wordpress/blog-central.png", "html_file": "blog-central", "is_premium": False},
            {"name": "News Hub", "description": "Professional news and magazine template with category organization.", "featured_image": "default_images/templates/featured_images/wordpress/news-hub.png", "html_file": "news-hub", "is_premium": False},
            {"name": "Personal Blog", "description": "Simple and elegant personal blog template with clean typography.", "featured_image": "default_images/templates/featured_images/wordpress/personal-blog.png", "html_file": "personal-blog", "is_premium": False},
            {"name": "Magazine Pro", "description": "Magazine-style template with featured articles and sidebar widgets.", "featured_image": "default_images/templates/featured_images/wordpress/magazine-pro.png", "html_file": "magazine-pro", "is_premium": False},
            
            # Portfolio & Creative
            {"name": "Portfolio Showcase", "description": "Creative portfolio template for artists, designers, and photographers.", "featured_image": "default_images/templates/featured_images/wordpress/portfolio-showcase.png", "html_file": "portfolio-showcase", "is_premium": False},
            {"name": "Creative Studio", "description": "Modern template for creative agencies and design studios.", "featured_image": "default_images/templates/featured_images/wordpress/creative-studio.png", "html_file": "creative-studio", "is_premium": False},
            {"name": "Photography Pro", "description": "Stunning photography template with full-screen image galleries.", "featured_image": "default_images/templates/featured_images/wordpress/photography-pro.png", "html_file": "photography-pro", "is_premium": False},
            {"name": "Artist Gallery", "description": "Art gallery template with portfolio sections and exhibition displays.", "featured_image": "default_images/templates/featured_images/wordpress/artist-gallery.png", "html_file": "artist-gallery", "is_premium": False},
            
            # Restaurant & Food
            {"name": "Restaurant Deluxe", "description": "Elegant restaurant template with menu showcase and reservation system.", "featured_image": "default_images/templates/featured_images/wordpress/restaurant-deluxe.png", "html_file": "restaurant-deluxe", "is_premium": False},
            {"name": "Cafe Modern", "description": "Cozy cafe template with menu display and location information.", "featured_image": "default_images/templates/featured_images/wordpress/cafe-modern.png", "html_file": "cafe-modern", "is_premium": False},
            {"name": "Food Blog", "description": "Recipe and food blog template with ingredient lists and cooking instructions.", "featured_image": "default_images/templates/featured_images/wordpress/food-blog.png", "html_file": "food-blog", "is_premium": False},
            {"name": "Bakery Fresh", "description": "Sweet bakery template with product showcases and ordering system.", "featured_image": "default_images/templates/featured_images/wordpress/bakery-fresh.png", "html_file": "bakery-fresh", "is_premium": False},
            
            # Health & Medical
            {"name": "Medical Center", "description": "Professional medical template with appointment booking and service listings.", "featured_image": "default_images/templates/featured_images/wordpress/medical-center.png", "html_file": "medical-center", "is_premium": False},
            {"name": "Dental Care", "description": "Clean dental clinic template with treatment information and contact forms.", "featured_image": "default_images/templates/featured_images/wordpress/dental-care.png", "html_file": "dental-care", "is_premium": False},
            {"name": "Fitness Gym", "description": "Dynamic fitness template with class schedules and trainer profiles.", "featured_image": "default_images/templates/featured_images/wordpress/fitness-gym.png", "html_file": "fitness-gym", "is_premium": False},
            {"name": "Wellness Spa", "description": "Relaxing spa template with service menus and booking functionality.", "featured_image": "default_images/templates/featured_images/wordpress/wellness-spa.png", "html_file": "wellness-spa", "is_premium": False},
            
            # Education & Learning
            {"name": "Education Hub", "description": "Comprehensive education template with course listings and student portals.", "featured_image": "default_images/templates/featured_images/wordpress/education-hub.png", "html_file": "education-hub", "is_premium": False},
            {"name": "Online Course", "description": "E-learning template with course management and progress tracking.", "featured_image": "default_images/templates/featured_images/wordpress/online-course.png", "html_file": "online-course", "is_premium": False},
            {"name": "University", "description": "Academic institution template with faculty pages and program information.", "featured_image": "default_images/templates/featured_images/wordpress/university.png", "html_file": "university", "is_premium": False},
            {"name": "School District", "description": "School template with event calendars and administrative information.", "featured_image": "default_images/templates/featured_images/wordpress/school-district.png", "html_file": "school-district", "is_premium": False},
            
            # Technology & SaaS
            {"name": "Tech Startup", "description": "Modern tech startup template with product features and team showcase.", "featured_image": "default_images/templates/featured_images/wordpress/tech-startup.png", "html_file": "tech-startup", "is_premium": False},
            {"name": "SaaS Product", "description": "Software-as-a-Service template with pricing tiers and feature comparisons.", "featured_image": "default_images/templates/featured_images/wordpress/saas-product.png", "html_file": "saas-product", "is_premium": False},
            {"name": "App Landing", "description": "Mobile app landing page template with download links and screenshots.", "featured_image": "default_images/templates/featured_images/wordpress/app-landing.png", "html_file": "app-landing", "is_premium": False},
            {"name": "IT Services", "description": "IT company template with service portfolios and support information.", "featured_image": "default_images/templates/featured_images/wordpress/it-services.png", "html_file": "it-services", "is_premium": False},
            
            # Real Estate & Property
            {"name": "Real Estate Pro", "description": "Property listing template with search filters and agent profiles.", "featured_image": "default_images/templates/featured_images/wordpress/real-estate-pro.png", "html_file": "real-estate-pro", "is_premium": False},
            {"name": "Property Manager", "description": "Property management template with rental listings and tenant portals.", "featured_image": "default_images/templates/featured_images/wordpress/property-manager.png", "html_file": "property-manager", "is_premium": False},
            {"name": "Home Builder", "description": "Construction company template with project galleries and service areas.", "featured_image": "default_images/templates/featured_images/wordpress/home-builder.png", "html_file": "home-builder", "is_premium": False},
            
            # Non-Profit & Community
            {"name": "Charity Foundation", "description": "Non-profit template with donation systems and volunteer registration.", "featured_image": "default_images/templates/featured_images/wordpress/charity-foundation.png", "html_file": "charity-foundation", "is_premium": False},
            {"name": "Community Center", "description": "Community organization template with event listings and member areas.", "featured_image": "default_images/templates/featured_images/wordpress/community-center.png", "html_file": "community-center", "is_premium": False},
            {"name": "Church Ministry", "description": "Religious organization template with sermon archives and event calendars.", "featured_image": "default_images/templates/featured_images/wordpress/church-ministry.png", "html_file": "church-ministry", "is_premium": False},
            
            # Personal & Lifestyle
            {"name": "Personal Website", "description": "Simple personal website template with about sections and contact information.", "featured_image": "default_images/templates/featured_images/wordpress/personal-website.png", "html_file": "personal-website", "is_premium": False},
            {"name": "Wedding Planner", "description": "Elegant wedding planning template with gallery and service packages.", "featured_image": "default_images/templates/featured_images/wordpress/wedding-planner.png", "html_file": "wedding-planner", "is_premium": False},
            {"name": "Travel Blog", "description": "Adventure travel blog template with destination guides and photo galleries.", "featured_image": "default_images/templates/featured_images/wordpress/travel-blog.png", "html_file": "travel-blog", "is_premium": False},
            {"name": "Lifestyle Blog", "description": "Lifestyle and fashion blog template with social media integration.", "featured_image": "default_images/templates/featured_images/wordpress/lifestyle-blog.png", "html_file": "lifestyle-blog", "is_premium": False},
            
            # Professional Services
            {"name": "Legal Firm", "description": "Law firm template with practice area descriptions and attorney profiles.", "featured_image": "default_images/templates/featured_images/wordpress/legal-firm.png", "html_file": "legal-firm", "is_premium": False},
            {"name": "Accounting Services", "description": "Financial services template with service descriptions and client testimonials.", "featured_image": "default_images/templates/featured_images/wordpress/accounting-services.png", "html_file": "accounting-services", "is_premium": False},
            {"name": "Insurance Agency", "description": "Insurance company template with policy information and quote requests.", "featured_image": "default_images/templates/featured_images/wordpress/insurance-agency.png", "html_file": "insurance-agency", "is_premium": False},
            
            # Entertainment & Events
            {"name": "Event Planner", "description": "Event planning template with portfolio galleries and service packages.", "featured_image": "default_images/templates/featured_images/wordpress/event-planner.png", "html_file": "event-planner", "is_premium": False},
            {"name": "Music Band", "description": "Band and musician template with music players and tour dates.", "featured_image": "default_images/templates/featured_images/wordpress/music-band.png", "html_file": "music-band", "is_premium": False},
            {"name": "DJ Services", "description": "DJ and entertainment template with music samples and booking forms.", "featured_image": "default_images/templates/featured_images/wordpress/dj-services.png", "html_file": "dj-services", "is_premium": False},
            
            # Automotive & Transport
            {"name": "Auto Dealership", "description": "Car dealership template with vehicle inventory and financing information.", "featured_image": "default_images/templates/featured_images/wordpress/auto-dealership.png", "html_file": "auto-dealership", "is_premium": False},
            {"name": "Auto Repair", "description": "Auto repair shop template with service menus and appointment booking.", "featured_image": "default_images/templates/featured_images/wordpress/auto-repair.png", "html_file": "auto-repair", "is_premium": False},
            {"name": "Transportation", "description": "Transportation company template with route information and booking systems.", "featured_image": "default_images/templates/featured_images/wordpress/transportation.png", "html_file": "transportation", "is_premium": False},
        ]

        # Create static HTML templates
        print("Creating static HTML templates...")
        self.create_static_templates(templates_data, available_images)
        
        # Create WordPress templates  
        print("Creating WordPress templates...")
        self.create_wordpress_templates(wordpress_templates_data)

        self.stdout.write(self.style.SUCCESS("Template table populated successfully!"))
        
    def create_static_templates(self, templates_data, available_images):
        """Create static HTML templates"""
        # Get all available HTML files in the directory
        #html_files = {f: f for f in os.listdir(templates_root) if f.endswith('.html')}

        for template_data in templates_data:
            html_file = template_data.get("html_file")
            image_name = os.path.basename(template_data["featured_image"])

            # Check if HTML file exists
            #if html_file not in html_files:
            #    self.stderr.write(self.style.WARNING(f"HTML file not found: {html_file} for template: {template_data['name']}"))
            #    continue

            # Check if featured image exists, fallback to default if missing
            if image_name not in available_images:
                self.stderr.write(self.style.WARNING(f"Image not found: {image_name}. Using default for template: {template_data['name']}"))
                featured_image = "default_images/templates/featured_images/default-template-image.png"
            else:
                featured_image = template_data["featured_image"]

            template_file_path = f"/home/devdmv-templates/htdocs/templates.devdmv.com/{html_file}"
            #demo_url = f"/preview/template/{uuid.uuid4().hex[:8]}/{template_data['name'].lower()}"

            try:
                template, created = Template.objects.update_or_create(
                    name=template_data["name"],
                    defaults={
                        "description": template_data["description"],
                        "template_file": template_file_path,
                        "web_platform": "static",
                        "is_premium": True,
                        "featured_image": featured_image,
                        "preview_mode": "interactive",
                        "template_dependencies": [
                            "html_templates/dist/css/tailwind.css",
                            "html_templates/dist/js/plugins.init.js",
                            "html_templates/dist/js/app.js",
                        ],
                        "tags": [template_data["name"].lower(), "tailwind", "responsive"],
                        
                    }
                )
                # Set demo_url after creation
                template.demo_url = f"https://templates.devdmv.com/{html_file}/"
                template.save()
                action = "Created" if created else "Updated"
                self.stdout.write(self.style.SUCCESS(f"{action} template: {template.name} at {template_file_path}"))
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"Error processing template '{template_data['name']}': {e}"))
                
    def create_wordpress_templates(self, templates_data):
        """Create WordPress templates with appropriate category assignments"""
        
        # Define category mappings for WordPress templates
        category_mappings = {
            # Business & Corporate
            'business-pro': 'Business',
            'corporate-plus': 'Business', 
            'agency-hub': 'Business',
            'consulting-expert': 'Business',
            
            # E-commerce
            'shop-master': 'E-commerce',
            'online-store': 'E-commerce',
            'fashion-boutique': 'E-commerce',
            
            # Blog & News
            'blog-central': 'Blog',
            'news-hub': 'Blog',
            'personal-blog': 'Blog',
            'magazine-pro': 'Blog',
            
            # Portfolio & Creative
            'portfolio-showcase': 'Portfolio',
            'creative-studio': 'Portfolio',
            'photography-pro': 'Portfolio',
            'artist-gallery': 'Portfolio',
            
            # Restaurant & Food
            'restaurant-deluxe': 'Restaurant',
            'cafe-modern': 'Restaurant',
            'food-blog': 'Restaurant',
            'bakery-fresh': 'Restaurant',
            
            # Health & Medical
            'medical-center': 'Health',
            'dental-care': 'Health',
            'fitness-gym': 'Health',
            'wellness-spa': 'Health',
            
            # Education
            'education-hub': 'Education',
            'online-course': 'Education',
            'university': 'Education',
            'school-district': 'Education',
            
            # Technology
            'tech-startup': 'Technology',
            'saas-product': 'Technology',
            'app-landing': 'Technology',
            'it-services': 'Technology',
            
            # Real Estate
            'real-estate-pro': 'Real Estate',
            'property-manager': 'Real Estate',
            'home-builder': 'Real Estate',
            
            # Non-Profit
            'charity-foundation': 'Non-Profit',
            'community-center': 'Non-Profit',
            'church-ministry': 'Non-Profit',
            
            # Personal
            'personal-website': 'Personal',
            'wedding-planner': 'Personal',
            'travel-blog': 'Personal',
            'lifestyle-blog': 'Personal',
            
            # Professional Services
            'legal-firm': 'Professional Services',
            'accounting-services': 'Professional Services',
            'insurance-agency': 'Professional Services',
            
            # Entertainment
            'event-planner': 'Entertainment',
            'music-band': 'Entertainment',
            'dj-services': 'Entertainment',
            
            # Automotive
            'auto-dealership': 'Automotive',
            'auto-repair': 'Automotive',
            'transportation': 'Automotive',
        }
        
        # Get or create additional categories for WordPress templates
        additional_categories = [
            'Health', 'Education', 'Technology', 'Real Estate', 'Non-Profit', 
            'Personal', 'Professional Services', 'Entertainment', 'Automotive'
        ]
        
        category_objects = {}
        for cat_name in additional_categories:
            category, created = TemplateCategory.objects.get_or_create(
                name=cat_name,
                defaults={
                    'description': f'{cat_name} websites and applications',
                    'is_active': True
                }
            )
            category_objects[cat_name] = category
            if created:
                print(f"Created new template category: {cat_name}")
        
        # Also get existing categories
        existing_categories = ['Business', 'Portfolio', 'E-commerce', 'Blog', 'Restaurant']
        for cat_name in existing_categories:
            try:
                category_objects[cat_name] = TemplateCategory.objects.get(name=cat_name)
            except TemplateCategory.DoesNotExist:
                category, created = TemplateCategory.objects.get_or_create(
                    name=cat_name,
                    defaults={
                        'description': f'{cat_name} websites and applications',
                        'is_active': True
                    }
                )
                category_objects[cat_name] = category
        
        for template_data in templates_data:
            template_name = template_data["name"]
            template_file = template_data["html_file"]
            
            # Get the appropriate category
            category_name = category_mappings.get(template_file, 'Business')  # Default to Business
            category = category_objects.get(category_name)
            
            if not category:
                print(f"Warning: Category '{category_name}' not found for template '{template_name}'")
                continue
                
            # Check if template already exists
            if Template.objects.filter(name=template_name, web_platform="wordpress").exists():
                print(f"WordPress template '{template_name}' already exists, skipping...")
                continue
            
            try:
                # Create template with correct field names
                template, created = Template.objects.update_or_create(
                    name=template_name,
                    web_platform="wordpress",
                    defaults={
                        "description": template_data["description"],
                        "template_file": f"wordpress-themes/{template_file}",  # Virtual path for WordPress themes
                        "is_premium": template_data.get("is_premium", False),
                        "featured_image": template_data["featured_image"],
                        "demo_url": f"https://wordpress.org/themes/{template_file}/",
                        "tags": ["wordpress", category_name.lower(), "free", "responsive"],
                        "template_dependencies": ["WordPress 5.0+"],
                        "is_active": True,
                        "version": "1.0",
                        "preview_mode": "iframe"
                    }
                )
                
                # Add template to the category's recommended templates
                if created:
                    category.recommended_templates.add(template)
                    category.save()
                
                action = "Created" if created else "Updated"
                print(f"{action} WordPress template: {template_name} in {category_name} category")
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"Error creating WordPress template '{template_name}': {e}"))