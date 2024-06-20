import geoip2.database
import os

def detect_location_by_ip(ip_address):
    try:
        # Get the absolute path to the GeoLite2-City.mmdb file
        base_dir = os.path.dirname(os.path.abspath(__file__))
        geoip_db_path = os.path.join(base_dir, 'GeoLite2-City.mmdb')
        
        # Open the GeoLite2 database
        reader = geoip2.database.Reader(geoip_db_path)
        
        # Get the location details
        response = reader.city(ip_address)
        country = response.country.name
        city = response.city.name
        latitude = response.location.latitude
        longitude = response.location.longitude

        location = {
            "ip_address": ip_address,
            "country": country,
            "city": city,
            "latitude": float(latitude) if latitude else None,  # Ensure it's a float
            "longitude": float(longitude) if longitude else None,  # Ensure it's a float
        }

        # Close the reader
        reader.close()

        return location

    except geoip2.errors.AddressNotFoundError:
        print("Location not found for the provided IP address")
        return None
    except Exception as e:
        print(f"An error occurred: {e}")
        return None

if __name__ == "__main__":
    ip_address = input("Enter an IP address: ")
    location = detect_location_by_ip(ip_address)
    if location:
        print("Location details:")
        print(f"IP Address: {location['ip_address']}")
        print(f"Country: {location['country']}")
        print(f"City: {location['city']}")
        print(f"Latitude: {location['latitude']}")
        print(f"Longitude: {location['longitude']}")
    else:
        print("Could not retrieve location details.")
