import json
import urllib.request
from urllib.parse import urlencode
import os
import sys
import socket
import ssl
from datetime import datetime
import requests
import whois
import certifi

# Class for checking domain availability and listing possible domain alternatives
class DomainChecker:
    def __init__(self, provided_domains, starting_index):
        self.starting_index = starting_index
        self.provided_domains = provided_domains    

    def check_domain_availability(self, domain_name):
        main_domain = domain_name.split('.')[-2] + '.' + domain_name.split('.')[-1]
        all_domains = self.get_all_domains(main_domain)
        # Check if the domain exists in the records
        for record in all_domains:
            if record['name'] == domain_name:
                return False  # Domain is taken

        return True  # Domain is available

    def list_possible_domains(self, domain_name):
        possible_tlds = ['.com', '.net', '.org', '.info', '.co']
        base_domain = domain_name.split('.')[0]

        # Generate domain alternatives
        possible_domains = [f"{base_domain}{tld}" for tld in possible_tlds]
        return possible_domains
    
    def validate_domain(self, domain):
        """ Validate the domain to ensure it does not contain any unexpected characters that could lead to SSRF. """
        import re
        if not re.match(r"^[a-zA-Z0-9-\.]+$", domain):
            raise ValueError("Invalid domain name")
        return domain

    def is_domain_available(self, domain):
        """ Check if a domain is available for registration. """
        try:
            whois_result = whois.whois(domain)
            return not whois_result.domain_name
        except:
            return True

    def process_domains(self):
        """ Process a list of domains and compile information. """
        analyzed_domains = []

        for domain in self.provided_domains:
            analyzed_domain = {}
            #validated_domain = self.validate_domain(domain)
            analyzed_domain['domain'] =  domain
            analyzed_domain['index'] = self.starting_index
            try:
                domain_info = self.is_domain_available(domain)
            except whois.parser.PywhoisError or Exception as e:
                continue    
            analyzed_domain['status'] = 'active' if domain_info else 'inactive'
            self.starting_index += 1
            analyzed_domains.append(analyzed_domain)
        return analyzed_domains