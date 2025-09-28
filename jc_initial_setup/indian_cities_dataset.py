from bs4 import BeautifulSoup
import requests
from jc_scripts.core.db import get_jc_collection, safe_insert
from bson import ObjectId
import pycountry
import unicodedata
from jc_scripts.core.logger import log

states_col = get_jc_collection("jobsconfirmed", "states")
countries_col = get_jc_collection("jobsconfirmed", "countries")
cities = get_jc_collection("jobsconfirmed", "cities")
states_cities = {}

import requests

url = "https://ecourts.gov.in/ecourts_home/index.php"

headers = {
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "accept-language": "en-US,en;q=0.9",
    "cache-control": "max-age=0",
    "referer": "https://www.google.com/",
    "sec-ch-ua": '"Chromium";v="140", "Not=A?Brand";v="24", "Brave";v="140"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "document",
    "sec-fetch-mode": "navigate",
    "sec-fetch-site": "cross-site",
    "sec-fetch-user": "?1",
    "sec-gpc": "1",
    "upgrade-insecure-requests": "1",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36",
}

cookies = {
    "PHPSESSID": "av2raupgudttnd7d2ir39tqmf2"
}

response = requests.get(url, headers=headers, cookies=cookies)

# Check response
if response.status_code == 200:
    soup = BeautifulSoup(response.content, 'lxml')
    select = soup.find("select", {"id": "sateist"})
    for option in select.find_all("option"):
        state_name = option.text.strip()
        if state_name and state_name == "Please Select Your State/UT":
            continue
        state_id = option['value'].strip()
        state1 = states_col.find_one({"name": {"$regex":state_name, "$options":"i"}})
        if state1 and state1.get("_id"):
            state = ObjectId(state1["_id"])
            state_name = state1["name"]
        else:
            log.warning(f"State not found in DB: {state_name}")
            continue
        if state_id:
            states_cities[state_name] = []
            # Insert state into DB
            country = countries_col.find_one({"name": "India"})
            # Fetch cities for this state
            city_url = f"https://ecourts.gov.in{state_id}"
            city_response = requests.get(city_url, headers=headers, cookies=cookies)
            if city_response.status_code == 200:
                city_soup = BeautifulSoup(city_response.content, 'lxml')
                city_select = city_soup.find("select", {"id": "sateist"})
                if city_select:
                    for city_option in city_select.find_all("option"):
                        city_name = city_option.text.strip()
                        if city_name and city_name != "Please Select Your District":
                            states_cities[state_name].append(city_name)
                            city_entry = {
                                "name": city_name,
                                "state": state,
                                "country": ObjectId(country["_id"])
                            }
                            safe_insert(cities, {"name": city_name, "state": state}, city_entry)
            else:
                log.warning(f"Failed to fetch cities for state {state_name}")
else:
    log.error(f"Error: {response.status_code}")

