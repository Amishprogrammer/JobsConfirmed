from jc_scripts.core.db import get_jc_collection, safe_insert
from bson import ObjectId
import pycountry
import unicodedata


# Get collections
countries_col = get_jc_collection("jobsconfirmed", "countries")
states_col = get_jc_collection("jobsconfirmed", "states")


def normalize_name(name):
    # Convert Unicode characters to closest ASCII equivalent
    return unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode('ascii')


# Load country mapping (ISO Alpha-2 → _id)
country_map = {}
for country in countries_col.find():
    country_map[country['short_name']] = country['_id']

# Insert states
for subdivision in pycountry.subdivisions:
    country_alpha2 = subdivision.country_code
    country_id = ObjectId(country_map.get(country_alpha2))
    
    if country_id:
        normalized_name = normalize_name(subdivision.name)
        state_entry = {
            "name": normalized_name,
            "country": country_id,
        }
        safe_insert(states_col, {"name": normalized_name, "country": country_id}, state_entry)
