from datetime import datetime, timedelta
from bs4 import BeautifulSoup
import time
import random
from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, safe_insert, upsert
from jc_scripts.core.insthyre.helpers.request_helpers import (get_session_with_retries, get_random_user_agent,
    session_get_response, session_get_response_with_post_method)
import pytz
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

def generate_full_cookie(session, ga4_property="0PQL61K7YN", ua_property="UA-45611607-3"):
    now = int(time.time())
    csrftoken = session.cookies.get("csrftoken", "")
    gid_client_id = random.randint(1000000000, 9999999999)
    gid = f"_gid=GA1.2.{gid_client_id}.{now}"
    ga_client_id = random.randint(100000000, 999999999)
    ga = f"_ga=GA1.2.{ga_client_id}.{now}"
    session_length = random.randint(300, 1800)
    event_count = random.randint(1, 100)
    ga4 = f"_ga_{ga4_property}=GS2.1.s{now}$o1$g1$t{now + session_length}$j{event_count}$l0$h0"
    gat = f"_gat_{ua_property}=1"
    cookie_string = f"csrftoken={csrftoken}; {gid}; {ga4}; {ga}; {gat}"
    return cookie_string

def collect_job_links_to_db(keywords):
    # session = get_session_with_retries()
    replaced = False
    for years in range(0, 40):
        if years>0:
            random_time = random.randint(600,1200)
            time_now = datetime.now(pytz.timezone('Asia/Kolkata')) + timedelta(seconds=random_time)
            log.info(f"Waiting for {random_time} seconds, will start at {time_now}")
            session.close()
            time.sleep(random_time)
        base_url = f"https://www.instahyre.com"
        search_url = f"https://www.instahyre.com/api/v1/job_search?company_size=0&isLandingPage=true&offset=0&job_type=0&years={years}"
        next_link = 'hehe'
        session = get_session_with_retries()
        meta_data = {}
        while next_link:
            instahyre_headers['user-agent'] = get_random_user_agent()
            instahyre_headers['referer'] = meta_data.get('previous','https://www.instahyre.com/search-jobs')
            if next_link == 'hehe':
                response, _ = session_get_response('instahyre', session, search_url, log, headers=instahyre_headers, tout=30,json_response=True, rate=1.18)
            else:
                response, _ = session_get_response('instahyre', session, search_url, log, headers=instahyre_headers, tout=30,json_response=True, rate=1.18)
            instahyre_headers['Cookie'] = generate_full_cookie(session)
            instahyre_headers["x-csrftoken"] = session.cookies.get("csrftoken")
            meta_data = response.get('meta',{})
            job_lists = response.get('objects',[])
            # log.info(f"Jobs for exp: {years} are :{job_lists}")
            count = 20
            for job_details in job_lists:
                job_doc = {}
                job_doc['job_title'] = job_details.get('title')
                job_doc['job_link'] = job_details.get('public_url')
                job_doc['location'] = job_details.get('locations')
                job_doc['source'] = 'Instahyre'
                job_doc['company'] = job_details.get('employer',{}).get('company_name','').lower()
                job_id = safe_insert(jc_jobs,{'job_link':job_doc.get('job_link')}, job_doc)
                if not job_id:
                    count -= 1
                    existing = jc_jobs.find_one({'job_link':job_doc.get('job_link')})
                    if not existing:
                        log.error(f"Insthyre job vanished post-insert: {job_doc.get('job_link')}")
                        continue
                    job_id = existing.get('_id')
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
            if count == 0:
                log.info(f"All jobs for exp: {years} are already in DB, moving to next experience level.")
                break
            if meta_data:
                next_link = meta_data.get('next')
                # if years == 12 and not replaced:
                #     replaced = True
                #     next_link = next_link.replace('&offset=20', '&offset=780')
                if next_link:
                    search_url = base_url + next_link


if __name__ == "__main__":
    collect_job_links_to_db(keywords="sales")
