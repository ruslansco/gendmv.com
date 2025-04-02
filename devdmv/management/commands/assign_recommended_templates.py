from django.core.management.base import BaseCommand
from ...models import TemplateCategory, Template

class Command(BaseCommand):
    help = 'Assign relevant templates to each category in the recommended_templates field.'

    # Helper method to fetch templates
    def get_templates(self, template_names):
        return Template.objects.filter(name__in=template_names)
    
    def get_all_templates(self):
        return Template.objects.all()
    
    def handle(self, *args, **kwargs):
        # Category-template mappings
        
        category_template_map = {
            "ALL CATEGORIES": [], 
            "ACCOUNTANT": ["Consulting", "Corporate", "Finance"],
            "ARCHITECT": ["Construction", "Interior Design", "Corporate"],
            "ARTIST": ["Portfolio", "Personal", "Creative"],
            "AUTO DETAILING": ["Auto Services", "Customer", "Small Business"],
            "AUTO REPAIR SHOP": ["Auto Services", "Mechanic", "Construction"],
            "BAKER": ["Food", "Cafe", "Personal"],
            "BARBER SHOP": ["Beauty Salon", "Customer", "Personal"],
            "BEAUTY SALON": ["Beauty", "Customer", "Spa"],
            "BOOKSTORE": ["E-Commerce", "Retail", "Personal"],
            "CAFE": ["Cafe", "Food", "Customer"],
            "CAR DEALER": ["Car Dealer", "Auto Services", "E-Commerce"],
            "CAR RENTAL": ["Travel", "Auto Services", "Customer"],
            "CHILD CARE": ["Daycare", "Education", "Personal"],
            "CLEANING SERVICE": ["Cleaning", "Customer", "Small Business"],
            "COFFEE SHOP": ["Cafe", "Food", "Personal"],
            "CONSTRUCTION": ["Construction", "Corporate", "Consulting"],
            "CONSULTANT": ["Consulting", "Corporate", "Finance"],
            "CONSULTING AGENCY": ["Consulting", "Corporate", "Marketing"],
            "CRAFTSMAN": ["Portfolio", "Small Business", "Creative"],
            "DAYCARE": ["Daycare", "Education", "Personal"],
            "DENTIST": ["Healthcare", "Medical", "Customer"],
            "DIGITAL MARKETING AGENCY": ["Marketing", "Digital", "Creative"],
            "E-COMMERCE": ["E-Commerce", "Retail", "Personal"],
            "E-COMMERCE STORE": ["E-Commerce", "Retail", "Fashion"],
            "EDUCATION": ["Course", "Education", "Personal"],
            "ELECTRICIAN": ["Small Business", "Mechanic", "Construction"],
            "EVENT PLANNER": ["Event", "Creative", "Personal"],
            "FASHION DESIGNER": ["Fashion", "Portfolio", "Personal"],
            "FINANCIAL ADVISOR": ["Finance", "Consulting", "Corporate"],
            "FITNESS TRAINER": ["Fitness", "Personal", "Creative"],
            "FLORIST": ["Retail", "Creative", "E-Commerce"],
            "FOOD BLOG": ["Food", "Personal", "Creative"],
            "FREELANCER": ["Portfolio", "Personal", "Creative"],
            "GYM": ["Fitness", "Corporate", "Personal"],
            "HEALTHCARE": ["Healthcare", "Medical", "Customer"],
            "HOME DECORATOR": ["Interior Design", "Portfolio", "Creative"],
            "HOME IMPROVEMENT": ["Construction", "Interior Design", "Corporate"],
            "IT SERVICES": ["IT", "Corporate", "Consulting"],
            "INSURANCE AGENT": ["Finance", "Corporate", "Consulting"],
            "INTERIOR DESIGNER": ["Interior Design", "Portfolio", "Creative"],
            "JEWELRY STORE": ["E-Commerce", "Retail", "Creative"],
            "LANDSCAPING": ["Construction", "Portfolio", "Small Business"],
            "LAW FIRM": ["Law", "Corporate", "Consulting"],
            "LAWYER": ["Law", "Corporate", "Consulting"],
            "LEGAL SERVICES": ["Law", "Corporate", "Consulting"],
            "MASSAGE THERAPIST": ["Spa", "Healthcare", "Personal"],
            "MECHANIC": ["Auto Services", "Mechanic", "Small Business"],
            "MEDICAL SPA": ["Spa", "Healthcare", "Medical"],
            "MOBILE APP DEVELOPER": ["App", "IT", "Corporate"],
            "MUSIC SCHOOL": ["Education", "Creative", "Course"],
            "MUSICIAN": ["Portfolio", "Creative", "Personal"],
            "NON-PROFIT ASSOCIATION": ["Charity", "Corporate", "Personal"],
            "NON-PROFIT ORGANIZATION": ["Charity", "Corporate", "Personal"],
            "PERSONAL BLOG": ["Personal", "Creative", "Portfolio"],
            "PERSONAL TRAINER": ["Fitness", "Personal", "Creative"],
            "PET BOARDING": ["Small Business", "Customer", "Personal"],
            "PET GROOMER": ["Small Business", "Customer", "Personal"],
            "PET SITTER": ["Small Business", "Customer", "Personal"],
            "PHOTOGRAPHER": ["Photography", "Portfolio", "Creative"],
            "PHOTOGRAPHY STUDIO": ["Photography", "Portfolio", "Creative"],
            "PLUMBER": ["Small Business", "Mechanic", "Construction"],
            "PUBLIC SPEAKER": ["Personal", "Corporate", "Portfolio"],
            "REAL ESTATE": ["Real Estate", "Corporate", "Consulting"],
            "REAL ESTATE AGENT": ["Real Estate", "Corporate", "Consulting"],
            "REALTOR": ["Real Estate", "Corporate", "Consulting"],
            "RESTAURANT": ["Food", "Cafe", "Customer"],
            "SOCCER COACH": ["Personal", "Education", "Course"],
            "SOFTWARE COMPANY": ["IT", "Corporate", "Digital"],
            "SPA": ["Spa", "Healthcare", "Personal"],
            "TECH CONSULTANT": ["IT", "Consulting", "Corporate"],
            "TECH STARTUP": ["IT", "Corporate", "Startup"],
            "TENNIS COACH": ["Personal", "Education", "Course"],
            "TRAVEL BLOG": ["Travel", "Creative", "Personal"],
            "TUTOR": ["Education", "Course", "Personal"],
            "VET": ["Healthcare", "Medical", "Customer"],
            "VETERINARIAN": ["Healthcare", "Medical", "Customer"],
            "WEB DESIGNER": ["Portfolio", "Creative", "IT"],
            "WEDDING PHOTOGRAPHER": ["Photography", "Portfolio", "Creative"],
            "WEDDING PLANNER": ["Event", "Creative", "Personal"],
            "WRITER": ["Personal", "Portfolio", "Creative"],
            "YOGA INSTRUCTOR": ["Yoga", "Fitness", "Personal"]
        }

        # Cache all templates
        all_templates = {t.name: t for t in Template.objects.all()}
        
        # Check for missing templates
        missing_templates = set()
        for template_names in category_template_map.values():
            missing_templates.update(name for name in template_names if name not in all_templates)
        if missing_templates:
            self.stdout.write(self.style.WARNING(f"Missing templates: {', '.join(missing_templates)}"))

        # Assign templates to categories
        for category_name, template_names in category_template_map.items():
            try:
                category = TemplateCategory.objects.get(name__iexact=category_name)
                templates = [all_templates[name] for name in template_names if name in all_templates]
                if templates:
                    category.recommended_templates.set(templates)
                    self.stdout.write(self.style.SUCCESS(f"Assigned {', '.join(t.name for t in templates)} to '{category_name}'"))
                else:
                    self.stdout.write(self.style.WARNING(f"No templates found for '{category_name}': {', '.join(template_names)}"))
            except TemplateCategory.DoesNotExist:
                self.stdout.write(self.style.WARNING(f"Category '{category_name}' does not exist"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error processing '{category_name}': {e}"))

        self.stdout.write(self.style.SUCCESS("Finished assigning templates to categories"))