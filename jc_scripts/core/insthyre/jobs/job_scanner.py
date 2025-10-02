from datetime import datetime
from bs4 import BeautifulSoup
from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, safe_insert, upsert
from jc_scripts.core.insthyre.helpers.request_helpers import (get_session_with_retries, 
    session_get_response, session_get_response_with_post_method)

jc_keywords = get_jc_collection('jobsconfirmed', 'keywords')
jc_jobs =  get_jc_collection('jobsconfirmed', 'jobs')
jc_jobs_alerts = get_jc_collection('jobsconfirmed', 'jobs_alerts')

instahyre_headers = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "en-US,en;q=0.5",
    "priority": "u=1, i",
    "referer": "https://www.instahyre.com/search-jobs",
    "sec-fetch-site": "same-origin",
    "sec-gpc": "1",
    "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/78.0.3904.97 Safari/537.36"
}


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
    for years in range(0,40):
        payload = {
            "company_size": 0,
            "isLandingPage": True,
            "job_type": 0,
            "skills": keywords.split(','),
            "years": years
        }
        base_url = f"https://www.instahyre.com"
        search_url = f"https://www.instahyre.com/api/v1/job_search"
        next_link = 'hehe'
        session = get_session_with_retries()
        while next_link:
            if next_link == 'hehe':
                response, _ = session_get_response('instahyre', session, search_url, log, headers=instahyre_headers, tout=30,json_response=True, params=payload)
            else:
                response, _ = session_get_response('instahyre', session, search_url, log, headers=instahyre_headers, tout=30,json_response=True)
            instahyre_headers['cookies'] = "csrftoken="+session.cookies.get("csrftoken")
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
                        if safe_insert(jc_jobs_alerts, {'job':job_id},job_alert_doc):
                            log.info(f"Job alert: {job_alert_doc}")
                    else:
                        keyword_doc_id = safe_insert(jc_keywords,{'keyword':key.lower()},{'keyword':key.lower()})
                        if keyword_doc_id:
                            job_alert_doc = {}
                            job_alert_doc['keyword'] = keyword_doc_id
                            job_alert_doc['job'] = job_id
                            job_alert_doc['experience'] = int(get_experience_key(years))
                            if safe_insert(jc_jobs_alerts, {'job':job_id},job_alert_doc):
                                log.info(f"Job alert: {job_alert_doc}")
            if meta_data:
                next_link = meta_data.get('next')
                if next_link:
                    search_url = base_url + meta_data.get('next','')
        
collect_job_links_to_db(keywords="Python")
