import uuid
import os
from django.conf import settings
from django.core.management.base import BaseCommand
from ...models import Template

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

        self.stdout.write(self.style.SUCCESS("Template table populated successfully!"))