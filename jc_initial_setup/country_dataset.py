import pycountry
import phonenumbers
from jc_scripts.core.db import safe_insert, get_jc_collection
from jc_scripts.core.logger import log

# Get collection
countries_collection = get_jc_collection('jobsconfirmed', "countries")

# Build reverse mapping: region -> [codes]
region_to_codes = {}
for code, regions in phonenumbers.COUNTRY_CODE_TO_REGION_CODE.items():
    for region in regions:
        region_to_codes.setdefault(region, []).append("+"+str(code))

# Prepare and insert country data
for country in pycountry.countries:
    entry = {
        "name": country.name,
        "short_name": country.alpha_2,
        "country_code": region_to_codes.get(country.alpha_2, [])
    }

    # Insert (safe upsert by name)
    safe_insert(countries_collection, {"name": country.name}, entry)

    # Debug print (optional)
    log.info(entry)
