from datetime import datetime
from bs4 import BeautifulSoup
import time
from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, safe_insert, upsert
from jc_scripts.core.insthyre.helpers.request_helpers import (get_session_with_retries, get_random_user_agent,
    session_get_response, session_get_response_with_post_method)

jc_keywords = get_jc_collection('jobsconfirmed', 'keywords')
jc_jobs =  get_jc_collection('jobsconfirmed', 'jobs')
jc_jobs_alerts = get_jc_collection('jobsconfirmed', 'jobalerts')

instahyre_headers = {
    "priority": "u=1, i",
    "referer": "https://www.instahyre.com/search-jobs",
    "sec-fetch-site": "same-origin",
    "sec-gpc": "1",
    "user-agent": get_random_user_agent()
}
instahyre_headers['Accept'] = 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8'
instahyre_headers['Accept-Language'] = 'en-US,en;q=0.5'
instahyre_headers['Accept-Encoding'] = 'gzip, deflate, br'

experience_levels= {
        "0": [0],
        "1": [1,2],
        "2": list(range(3,7)),
        "3": list(range(7,13)),
        "4": list(range(13,21)),
        "5": list(range(21,31)),
        "6": list(range(31,40))
    }

def get_experience_key(value: int) -> str | None:
    """
    Return the key of the experience_levels dict
    into which the given value falls.
    If not found, return None.
    """
    for key, years in experience_levels.items():
        if value in years:
            return key
    return None

def collect_job_links_to_db(keywords):
    # session = get_session_with_retries()
    for years in range(0, 41):
        if years>0:
            log.info("Waiting for 20 minutes")
            session.close()
            time.sleep(1200)
        base_url = f"https://www.instahyre.com"
        search_url = f"https://www.instahyre.com/api/v1/job_search?company_size=0&isLandingPage=true&job_type=0&years={years}"
        next_link = 'hehe'
        session = get_session_with_retries()
        meta_data = {}
        while next_link:
            instahyre_headers['user-agent'] = get_random_user_agent()
            instahyre_headers['referer'] = meta_data.get('previous','https://www.instahyre.com/search-jobs')
            if next_link == 'hehe':
                response, _ = session_get_response('instahyre', session, search_url, log, headers=instahyre_headers, tout=30,json_response=True, rate=0.02)
            else:
                response, _ = session_get_response('instahyre', session, search_url, log, headers=instahyre_headers, tout=30,json_response=True, rate=0.02)
            instahyre_headers['cookies'] = "csrftoken="+session.cookies.get("csrftoken")+"_gid=GA1.2.1297319002.1759502919; _ga_0PQL61K7YN=GS2.1.s1759502890$o1$g1$t1759504440$j60$l0$h0; _ga=GA1.2.999731459.1759502890; _gat_UA-45611607-3=1"
            instahyre_headers["x-csrftoken"] = session.cookies.get("csrftoken")
            meta_data = response.get('meta','')
            for job_details in response.get('objects'):
                job_doc = {}
                job_doc['job_title'] = job_details.get('title')
                job_doc['job_link'] = job_details.get('public_url')
                job_doc['location'] = job_details.get('locations')
                job_doc['source'] = 'Instahyre'
                job_doc['company'] = job_details.get('employer',{}).get('company_name','').lower()
                job_id = safe_insert(jc_jobs,{'job_link':job_doc.get('job_link')}, job_doc)
                if not job_id:
                    job_id = jc_jobs.find_one({'job_link':job_doc.get('job_link')}).get('_id')
                for key in job_details.get('keywords',[]):
                    keyword_doc = jc_keywords.find_one({'keyword':key.lower()})
                    if keyword_doc:
                        job_alert_doc = {}
                        job_alert_doc['keyword'] = keyword_doc.get('_id')
                        job_alert_doc['job'] = job_id
                        job_alert_doc['experience'] = int(get_experience_key(years))
                        if safe_insert(jc_jobs_alerts, job_alert_doc,job_alert_doc):
                            log.info(f"Job alert: {job_alert_doc}")
                    else:
                        keyword_doc_id = safe_insert(jc_keywords,{'keyword':key.lower()},{'keyword':key.lower()})
                        if keyword_doc_id:
                            job_alert_doc = {}
                            job_alert_doc['keyword'] = keyword_doc_id
                            job_alert_doc['job'] = job_id
                            job_alert_doc['experience'] = int(get_experience_key(years))
                            if safe_insert(jc_jobs_alerts, job_alert_doc,job_alert_doc):
                                log.info(f"Job alert: {job_alert_doc}")
            if meta_data:
                next_link = meta_data.get('next')
                if next_link:
                    search_url = base_url + meta_data.get('next','')
        
collect_job_links_to_db(keywords="sales")
