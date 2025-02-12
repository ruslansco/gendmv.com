from django.core.management.base import BaseCommand
import requests
from ...models import DomainPricing
from django.conf import settings

class Command(BaseCommand):
    help = "Fetch and update domain pricing from Porkbun"

    def handle(self, *args, **kwargs):
        result = self.update_domain_pricing()
        self.stdout.write(self.style.SUCCESS(result.get("success", result.get("error"))))

    def update_domain_pricing(self):
        """
        Fetches domain pricing from Porkbun API and updates the database.
        """
        PORKBUN_API_URL = "https://api.porkbun.com/api/json/v3/pricing/get"

        try:
            response = requests.post(PORKBUN_API_URL, json={
                "api_key": settings.PORKBUN_PUBLIC_KEY,
                "api_secret": settings.PORKBUN_SECRET_KEY,
            })

            if response.status_code != 200:
                return {"error": f"Failed to fetch pricing. HTTP {response.status_code}"}

            data = response.json()

            if "pricing" not in data:
                return {"error": "Invalid API response format"}

            domain_entries = []
            for tld, details in data["pricing"].items():
                domain, created = DomainPricing.objects.update_or_create(
                    tld=f".{tld}",  # Ensure TLD format like ".com"
                    defaults={
                        "registration_price": float(details.get("registration", 0.0).replace(',', '')),
                        "renewal_price": float(details.get("renewal", 0.0).replace(',', '')),
                        "transfer_price": float(details.get("transfer", 0.0).replace(',', '')),
                        "coupons": details.get("coupons", []),  # Default to an empty list
                        "special_type": details.get("specialType", ""),  # Handle optional specialType
                    }
                )
                # You could append to domain_entries if you want to track how many domains were processed
                domain_entries.append(domain)

            return {"success": f"Updated {len(domain_entries)} domain pricing records successfully."}

        except requests.exceptions.RequestException as e:
            return {"error": f"Network error: {str(e)}"}
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}
