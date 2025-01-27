import uuid
import os
from django.conf import settings
from django.core.management.base import BaseCommand
from ...models import Template

class Command(BaseCommand):
    help = 'Populate the Template table with initial data.'

    def handle(self, *args, **kwargs):
        image_files = [
            "ai.jpg", "app.jpg", "blog-demo.jpg", "business.jpg", "cafe.png", "christmas.png", "classic-app.png", 
            "classic-business.png", "classic-saas.jpg", "cleaner.png", "comingsoon.png", "construction.png", 
            "consulting.jpg", "corporate-two.jpg", "corporate.jpg", "crypto.jpg", "event.png", "food-blog.png", 
            "furniture.png", "gym.jpg", "hotel.jpg", "it.jpg", "it-2.png", "life-coach.png", "marketing.jpg", 
            "personal.jpg", "photography.jpg", "saas.jpg", "spa.png", "startup.jpg", "yoga.png"
        ]
              
        templates_data = [
            {"name": "Cafe", "description": "A modern and cozy cafe template with a welcoming design.", "featured_image": "default_images/templates/featured_images/cafe.png"},
            {"name": "Customer", "description": "A customer-focused template ideal for service-oriented businesses.", "featured_image": "default_images/templates/featured_images/customer.png"},
            {"name": "Hospital", "description": "A clean and professional hospital template suitable for healthcare institutions.", "featured_image": "default_images/templates/featured_images/hospital.png"},
            {"name": "About", "description": "A versatile about page template to introduce your company or organization.", "featured_image": "default_images/templates/featured_images/about.png"},
            {"name": "Charity", "description": "A heartwarming charity template to showcase non-profit initiatives.", "featured_image": "default_images/templates/featured_images/charity.png"},
            {"name": "Digital", "description": "A sleek digital template for showcasing tech-related services and products.", "featured_image": "default_images/templates/featured_images/digital.png"},
            {"name": "Hosting", "description": "A reliable hosting template designed for web hosting services.", "featured_image": "default_images/templates/featured_images/hosting.png"},
            {"name": "App", "description": "A dynamic app template perfect for showcasing mobile or web applications.", "featured_image": "default_images/templates/featured_images/app.png"},
            {"name": "Client", "description": "A professional client template to highlight client testimonials and projects.", "featured_image": "default_images/templates/featured_images/client.png"},
            {"name": "Company", "description": "A corporate company template suitable for business presentations.", "featured_image": "default_images/templates/featured_images/company.png"},
            {"name": "Construction", "description": "A robust construction template for showcasing construction projects and services.", "featured_image": "default_images/templates/featured_images/construction.png"},
            {"name": "Consulting", "description": "A strategic consulting template ideal for consulting firms.", "featured_image": "default_images/templates/featured_images/consulting.png"},
            {"name": "Course", "description": "An educational course template for online learning platforms.", "featured_image": "default_images/templates/featured_images/course.png"},
            {"name": "Crypto", "description": "A futuristic crypto template designed for cryptocurrency platforms.", "featured_image": "default_images/templates/featured_images/crypto.png"},
            {"name": "Cowork", "description": "A collaborative coworking space template to promote shared office spaces.", "featured_image": "default_images/templates/featured_images/cowork.png"},
            {"name": "Food", "description": "A delicious food template perfect for restaurants and cafes.", "featured_image": "default_images/templates/featured_images/food-blog.png"},
            {"name": "Furniture", "description": "A stylish furniture template for showcasing home and office furniture.", "featured_image": "default_images/templates/featured_images/furniture.png"},
            {"name": "Gym", "description": "A high-energy gym template designed for fitness centers and gyms.", "featured_image": "default_images/templates/featured_images/gym.jpg"},
            {"name": "Hotel", "description": "A luxurious hotel template ideal for hospitality businesses.", "featured_image": "default_images/templates/featured_images/hotel.jpg"},
            {"name": "IT", "description": "An innovative IT template for tech companies and startups.", "featured_image": "default_images/templates/featured_images/it.jpg"},
            {"name": "Job", "description": "A professional job template designed for job boards and HR agencies.", "featured_image": "default_images/templates/featured_images/job.jpg"},
            {"name": "Law", "description": "A trustworthy law template suitable for legal practices and law firms.", "featured_image": "default_images/templates/featured_images/law.png"},
            {"name": "Marketing", "description": "A creative marketing template for promoting marketing services.", "featured_image": "default_images/templates/featured_images/marketing.jpg"},
            {"name": "NFT", "description": "A modern NFT template for showcasing non-fungible tokens.", "featured_image": "default_images/templates/featured_images/nft.png"},
            {"name": "Personal", "description": "A personal portfolio template to highlight individual achievements.", "featured_image": "default_images/templates/featured_images/personal.jpg"},
            {"name": "Photography", "description": "A stunning photography template for showcasing photographic works.", "featured_image": "default_images/templates/featured_images/photography.jpg"},
            {"name": "Portfolio", "description": "A versatile portfolio template to display various projects.", "featured_image": "default_images/templates/featured_images/portfolio.png"},
            {"name": "Real", "description": "A realistic real estate template for showcasing property listings.", "featured_image": "default_images/templates/featured_images/real.png"},
            {"name": "SaaS", "description": "A sleek SaaS template designed for software as a service companies.", "featured_image": "default_images/templates/featured_images/saas.jpg"},
            {"name": "Spa", "description": "A relaxing spa template ideal for wellness and beauty services.", "featured_image": "default_images/templates/featured_images/spa.png"},
            {"name": "Startup", "description": "An innovative startup template for emerging businesses.", "featured_image": "default_images/templates/featured_images/startup.jpg"},
            {"name": "Studio", "description": "A creative studio template for design and art studios.", "featured_image": "default_images/templates/featured_images/studio.png"},
            {"name": "Utility", "description": "A practical utility template for showcasing utility services.", "featured_image": "default_images/templates/featured_images/utility.png"},
            {"name": "Yoga", "description": "A calming yoga template perfect for yoga studios and instructors.", "featured_image": "default_images/templates/featured_images/yoga.png"},
            {"name": "Accountant", "description": "A professional template for accounting firms and financial advisors.", "featured_image": "default_images/templates/featured_images/accountant.png"},
            {"name": "Artist", "description": "An artistic template for showcasing creative works and portfolios.", "featured_image": "default_images/templates/featured_images/artist.png"},
            {"name": "Music School", "description": "A vibrant template for music schools and academies.", "featured_image": "default_images/templates/featured_images/music-school.png"},
            {"name": "Auto Repair Shop", "description": "A practical template for auto repair shops and garages.", "featured_image": "default_images/templates/featured_images/auto-repair-shop.png"},
            {"name": "Beauty Salon", "description": "An elegant template for beauty salons and spas.", "featured_image": "default_images/templates/featured_images/beauty-salon.png"},
            {"name": "Lawyer", "description": "A classic template for lawyers and legal professionals.", "featured_image": "default_images/templates/featured_images/lawyer.png"},
            {"name": "Music School", "description": "A vibrant template for music schools and academies.", "featured_image": "default_images/templates/featured_images/music-school.png"},
            {"name": "Wedding Planner", "description": "An exquisite template for wedding planning services.", "featured_image": "default_images/templates/featured_images/wedding-planner.png"},
            {"name": "Writer", "description": "A stylish template for writers and bloggers.", "featured_image": "default_images/templates/featured_images/writer.png"},
            {"name": "Accountant", "description": "A professional template for accounting firms and financial advisors.", "featured_image": "default_images/templates/featured_images/accountant.png"},
            {"name": "Auto Detailing", "description": "A sleek template for auto detailing services and garages.", "featured_image": "default_images/templates/featured_images/auto-detailing.png"},
            {"name": "Car Dealer", "description": "A dynamic template for car dealerships showcasing vehicle inventory.", "featured_image": "default_images/templates/featured_images/car-dealer.png"},
            {"name": "Cleaning Service", "description": "A clean and modern template ideal for cleaning businesses.", "featured_image": "default_images/templates/featured_images/cleaning-service.png"},
            {"name": "Dentist", "description": "A professional dental clinic template designed for healthcare providers.", "featured_image": "default_images/templates/featured_images/dentist.png"},
            {"name": "Law Firm", "description": "A classic and elegant template for law firms and attorneys.", "featured_image": "default_images/templates/featured_images/law-firm.png"},
            {"name": "Home Services", "description": "A practical template designed for home improvement and repair services.", "featured_image": "default_images/templates/featured_images/home-services.png"},
        ]        
        templates_data = [
]


        # Define the folder path for images
        image_folder_path = os.path.join(settings.MEDIA_ROOT, "default_images/templates/featured_images")
        available_images = set(os.listdir(image_folder_path))

        for template_data in templates_data:
            image_name = os.path.basename(template_data["featured_image"])
            if image_name not in available_images:
                self.stderr.write(self.style.WARNING(f"Image not found: {image_name}. Skipping template: {template_data['name']}"))
                continue

            try:
                template, created = Template.objects.update_or_create(
                    name=template_data["name"],
                    defaults={
                        "description": template_data["description"],
                        "template_file": f"{template_data['name'].lower()}.html",
                        "web_platform": "static",  # Default web platform
                        "is_premium": True,  # Mark as premium by default
                        "featured_image": template_data["featured_image"],
                    }
                )
                action = "Created" if created else "Updated"
                self.stdout.write(self.style.SUCCESS(f"{action} template: {template.name}"))
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"Error processing template '{template_data['name']}': {e}"))

        self.stdout.write(self.style.SUCCESS("Template table populated successfully!"))