import uuid
from django.core.management.base import BaseCommand
from ...models import TemplateImage

    image_path = models.ImageField(upload_to=get_template_image_upload_path, default='default_images/default-template-additional-image.png', help_text="The path to the image.")
    caption = models.CharField(max_length=255, blank=True, null=True, help_text="Optional caption for the image.")
    alt_text = models.CharField(max_length=255, blank=True, null=True, help_text="Alternative text for accessibility.")
    order = models.PositiveIntegerField(default=0, help_text="The order in which the image will appear.")
    file_size = models.PositiveIntegerField(blank=True, null=True, help_text="Size of the image file in bytes.")
    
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
            {"name": "Food", "description": "A delicious food template perfect for restaurants and cafes.", "featured_image": "default_images/templates/featured_images/food.png"},
            {"name": "Furniture", "description": "A stylish furniture template for showcasing home and office furniture.", "featured_image": "default_images/templates/featured_images/furniture.png"},
            {"name": "Gym", "description": "A high-energy gym template designed for fitness centers and gyms.", "featured_image": "default_images/templates/featured_images/gym.png"},
            {"name": "Hotel", "description": "A luxurious hotel template ideal for hospitality businesses.", "featured_image": "default_images/templates/featured_images/hotel.png"},
            {"name": "IT", "description": "An innovative IT template for tech companies and startups.", "featured_image": "default_images/templates/featured_images/it.png"},
            {"name": "Job", "description": "A professional job template designed for job boards and HR agencies.", "featured_image": "default_images/templates/featured_images/ob.png"},
            {"name": "Law", "description": "A trustworthy law template suitable for legal practices and law firms.", "featured_image": "default_images/templates/featured_images/law.png"},
            {"name": "Marketing", "description": "A creative marketing template for promoting marketing services.", "featured_image": "default_images/templates/featured_images/marketing.png"},
            {"name": "NFT", "description": "A modern NFT template for showcasing non-fungible tokens.", "featured_image": "default_images/templates/featured_images/nft.png"},
            {"name": "Personal", "description": "A personal portfolio template to highlight individual achievements.", "featured_image": "default_images/templates/featured_images/personal.png"},
            {"name": "Photography", "description": "A stunning photography template for showcasing photographic works.", "featured_image": "default_images/templates/featured_images/photography.png"},
            {"name": "Portfolio", "description": "A versatile portfolio template to display various projects.", "featured_image": "default_images/templates/featured_images/portfolio.png"},
            {"name": "Real", "description": "A realistic real estate template for showcasing property listings.", "featured_image": "default_images/templates/featured_images/real.png"},
            {"name": "SaaS", "description": "A sleek SaaS template designed for software as a service companies.", "featured_image": "default_images/templates/featured_images/saas.png"},
            {"name": "Spa", "description": "A relaxing spa template ideal for wellness and beauty services.", "featured_image": "default_images/templates/featured_images/spa.png"},
            {"name": "Startup", "description": "An innovative startup template for emerging businesses.", "featured_image": "default_images/templates/featured_images/startup.png"},
            {"name": "Studio", "description": "A creative studio template for design and art studios.", "featured_image": "default_images/templates/featured_images/studio.png"},
            {"name": "Utility", "description": "A practical utility template for showcasing utility services.", "featured_image": "default_images/templates/featured_images/utility.png"},
            {"name": "Yoga", "description": "A calming yoga template perfect for yoga studios and instructors.", "featured_image": "default_images/templates/featured_images/yoga.png"},
        ]

        for template_data in templates_data:
            Template.objects.update_or_create(
                name=template_data['name'],
                defaults={
                    'description': template_data['description'],
                    'template_file': f'{template_data["name"].lower()}.html',
                    'web_platform': f'static',
                    'is_premium': True,
                    'featured_image': template_data['featured_image'],          
                }
            )

        self.stdout.write(self.style.SUCCESS('Successfully populated the Template table with featured images.'))
