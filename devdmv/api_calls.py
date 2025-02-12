import json
import re
import dns.resolver

class DomainChecker:
    def __init__(self, provided_domains, starting_index):
        self.starting_index = starting_index
        self.provided_domains = provided_domains    

    def validate_domain(self, domain):
        """ Validate the domain to ensure it contains only valid characters. """
        if not re.match(r"^[a-zA-Z0-9-\.]+$", domain):
            raise ValueError(f"Invalid domain name: {domain}")
        return domain

    def is_domain_available_dns(self, domain):
        """Check if a domain is available using DNS queries."""
        try:
            # Check for A record (IPv4) and NS record (nameservers)
            dns.resolver.resolve(domain, 'A')  
            dns.resolver.resolve(domain, 'NS')  
            return False  # Domain has records, so it's occupied
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.LifetimeTimeout):
            return True  # Domain has no DNS records, likely available
        except Exception as e:
            print(f"DNS lookup error for {domain}: {e}")
            return True  # Assume available if lookup fails

    def process_domains(self):
        """ Process a list of domains and check their availability. """
        analyzed_domains = []
        
        for domain in self.provided_domains:
            analyzed_domain = {}
            validated_domain = self.validate_domain(domain)
            analyzed_domain['domain_name'] = validated_domain
            analyzed_domain['index'] = self.starting_index
            
            try:
                domain_info = self.is_domain_available_dns(validated_domain)
                print(f"Checked {validated_domain}: Available={domain_info}")
            except Exception as e:
                print(f"Error checking {validated_domain}: {str(e)}")
                continue  

            analyzed_domain['status'] = 'available' if domain_info else 'unavailable'
            self.starting_index += 1
            analyzed_domains.append(analyzed_domain)

        return analyzed_domains
