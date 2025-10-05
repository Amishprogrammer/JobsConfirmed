import requests
import time
import random
import os
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, upsert, safe_insert

colleges = get_jc_collection('jobsconfirmed', 'collegedata')


BASE_URL = "https://www.whed.net/results_institutions.php"


headers = {
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "accept-language": "en-US,en;q=0.5",
    "cache-control": "max-age=0",
    "content-type": "application/x-www-form-urlencoded",
    "origin": "https://www.whed.net",
    "priority": "u=0, i",
    "referer": "https://www.whed.net/results_institutions.php",
    "sec-ch-ua": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Brave\";v=\"140\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-fetch-dest": "document",
    "sec-fetch-mode": "navigate",
    "sec-fetch-site": "same-origin",
    "sec-fetch-user": "?1",
    "sec-gpc": "1",
    "upgrade-insecure-requests": "1",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
}


base_payload = {
    "where": "TSokVSE1JC0oKiQ5NDNXKUc7RiVNOTJRJjNVLUQ6NzhMMURdMzkmNUcqMiEhMVQlKTNFLTQqIjxLPFYtSQo4OTZZQzkySEcoJEUuKCQpLzNUUSUwNFhAMzRdJDEyREkKYAo",
    "requete": "(science)",
    "total": "18920",
    "ret": "home.php",
    "Chp0": "science",
    "Chp1": "",
    "Chp2": "",
    "Chp3": "",
    "Chp4": "",
    "Chp5": "",
    "debut": "0",
    "use": "",
    "afftri": "yes",
    "stat": "All",
    "sort": "IAUMember DESC,Country,InstNameEnglish,iBranchName",
    "nbr_ref_pge": "100"
}


start_page = 0
end_page = 18920
step = 100
max_retries = 3
retry_delay = 5

def parse_detail_page(html_content):
    """
    Parses the HTML of a single institution's detail page and
    extracts key information into a dictionary.
    """
    soup = BeautifulSoup(html_content, "html.parser")
    data = {}


    try:
        data['institution_name'] = soup.find("div", class_="detail_name").text.strip()
    except AttributeError:
        data['institution_name'] = None
    
    try:
        data['iau_id'] = soup.find("p", class_="tools").find("span").text.strip()
    except AttributeError:
        data['iau_id'] = None
    
    try:
        data['whed_url'] = soup.find("p", class_="tools").find("a", href=True)['href']
    except AttributeError:
        data['whed_url'] = None
    
    try:
        data['country'] = soup.find("p", class_="country").text.strip()
    except AttributeError:
        data['country'] = None


    def parse_dl_section(soup_section):
        section_data = {}
        for dt_span in soup_section.find_all("span", class_="dt"):
            key = dt_span.text.strip()

            dd_div = dt_span.find_next_sibling("div", class_="dd")
            if dd_div:

                libelle_spans = dd_div.find_all("span", class_="libelle")
                if libelle_spans:

                    sub_data = {}
                    for libelle_span in libelle_spans:
                        sub_key = libelle_span.text.strip().replace(":", "")
                        contenu_span = libelle_span.find_next_sibling("span", class_="contenu")
                        if contenu_span:
                            sub_data[sub_key] = contenu_span.text.strip()
                        else:
                            sub_data[sub_key] = None
                    section_data[key] = sub_data
                else:

                    section_data[key] = " ".join(p.text.strip() for p in dd_div.find_all('p'))
                    if not section_data[key]:
                        section_data[key] = dd_div.text.strip()
            else:
                section_data[key] = None
        return section_data
    

    general_info_section = soup.find("a", {"name": "ancre1"})
    if general_info_section:

        general_info_container = general_info_section.find_next("div", class_="dl")
        if general_info_container:
            data['general_information'] = parse_dl_section(general_info_container.parent)


    officers = []
    officers_section = soup.find("a", {"name": "ancre2"})
    if officers_section:
        for p in officers_section.find_next("div", class_="dd").find_all("p", class_="principal"):
            officer = {}
            officer['name'] = p.text.replace("Head :", "").replace("Senior Administrative Officer :", "").replace("International Relations Officer :", "").strip()
            
            job_title_p = p.find_next_sibling("p")
            if job_title_p and job_title_p.find("span", class_="libelle"):
                job_title_span = job_title_p.find("span", class_="contenu")
                officer['job_title'] = job_title_span.text.strip() if job_title_span else None
            
            officers.append(officer)
    data['officers'] = officers


    divisions = []
    divisions_section = soup.find("a", {"name": "ancre3"})
    if divisions_section:
        for div_container in divisions_section.find_next("div", class_="dd").find_all("div", recursive=False):
            if div_container.find("p", class_="principal"):
                division = {}
                division['campus'] = div_container.find("p", class_="principal").text.replace("Campus :", "").strip()
                
                fields_of_study = div_container.find("span", string="Fields of study:")
                if fields_of_study:
                    fields_of_study_content = fields_of_study.find_next_sibling("span", class_="contenu")
                    division['fields_of_study'] = [f.strip() for f in fields_of_study_content.text.strip().split(',')] if fields_of_study_content else []

                more_details = div_container.find("span", string="More details:")
                if more_details:
                    more_details_content = more_details.find_next_sibling("span", class_="contenu")
                    division['more_details'] = more_details_content.text.strip() if more_details_content else None
                
                divisions.append(division)
    data['divisions'] = divisions


    degrees = []
    degrees_section = soup.find("a", {"name": "ancre4"})
    if degrees_section:
        for degree_container in degrees_section.find_next("div", class_="dd").find_all("div", recursive=False):
            if degree_container.find("p", class_="principal"):
                degree = {}
                degree['title'] = degree_container.find("p", class_="principal").text.strip()
                
                fields_of_study = degree_container.find("span", string="Fields of study:")
                if fields_of_study:
                    fields_of_study_content = fields_of_study.find_next_sibling("span", class_="contenu")
                    degree['fields_of_study'] = [f.strip() for f in fields_of_study_content.text.strip().split(',')] if fields_of_study_content else []
                
                degrees.append(degree)
    data['degrees'] = degrees


    data['periodicals'] = []
    data['students'] = {}
    periodicals_section = soup.find("a", {"name": "ancre5"})
    if periodicals_section:
        periodicals_dt = periodicals_section.find_next("span", class_="dt", string="Periodicals")
        if periodicals_dt:
            periodicals_dd = periodicals_dt.find_next_sibling("div", class_="dd")
            if periodicals_dd:
                data['periodicals'] = [p.text.strip() for p in periodicals_dd.find_all("p", class_="principal")]


        students_dt = periodicals_section.find_next("span", class_="dt", string="Students")
        if students_dt:
            students_dd = students_dt.find_next_sibling("div", class_="dd")
            if students_dd:
                try:
                    stats_year = students_dd.find("span", class_="libelle", string="Statistics Year:").find_next_sibling("span", class_="contenu").text.strip()
                    data['students']['statistics_year'] = stats_year
                except AttributeError:
                    data['students']['statistics_year'] = None
                
                try:
                    total_students = students_dd.find("span", class_="libelle", string="Total:").find_next_sibling("span", class_="contenu").text.strip()
                    data['students']['total'] = total_students
                except AttributeError:
                    data['students']['total'] = None

    return data



all_detail_links = set()
all_institutions_data = []
session = requests.Session()
session.headers.update(headers)

log.info("Starting to scrape paginated result pages...")

for debut in range(start_page, end_page + 1, step):
    payload = base_payload.copy()
    payload["debut"] = str(debut)

    success = False
    for attempt in range(1, max_retries + 1):
        try:
            resp = session.post(BASE_URL, data=payload, timeout=20)
            log.info(f"[{debut}] HTTP {resp.status_code} (attempt {attempt})")

            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                links = soup.find_all("a", href=True)
                

                for a in links:
                    if 'detail_institution.php' in a['href']:
                        full_link = urljoin(BASE_URL, a['href'])
                        all_detail_links.add(full_link)
                
                log.info(f"[success] Collected links from debut={debut}. Total links so far: {len(all_detail_links)}")
                success = True
                break
            else:
                log.warning(f"[warn] Non-200 status. Sleeping {retry_delay}s then retry.")
                time.sleep(retry_delay)
        except requests.RequestException as e:
            log.error(f"[error] Request failed for debut={debut}: {e}. Attempt {attempt}/{max_retries}")
            time.sleep(retry_delay * attempt)

    if not success:
        log.error(f"[fail] Could not fetch debut={debut} after {max_retries} attempts. Continuing to next.")


    time.sleep(random.uniform(1.0, 3.0))


detail_links_list = list(all_detail_links)
log.info(f"\nFinished collecting links. Found a total of {len(detail_links_list)} unique detail links.")


log.info("Starting to fetch and parse individual detail pages...")
count = 0
for i, link in enumerate(detail_links_list, 1):
    try:
        r = session.get(link, timeout=10)
        log.info(f"[{i}/{len(detail_links_list)}] Fetched {link} with status: {r.status_code}")
        
        if r.status_code == 200:

            institution_data = parse_detail_page(r.text)
            if safe_insert(colleges, {"iau_id": institution_data.get("iau_id")}, institution_data):
                count += 1
        else:
            log.warning(f"Non-200 status for {link}. Skipping.")
        
    except requests.RequestException as e:
        log.error(f"[{i}/{len(detail_links_list)}] Failed to fetch {link}, error: {e}")


    time.sleep(random.uniform(0.5, 1.5))

log.info(f"\nCompleted fetching detail pages. Successfully stored {count} new institutions in the database.")