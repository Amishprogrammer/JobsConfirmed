import re
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
import time
import string
import random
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
instahyre_headers['Accept'] = 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8'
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
def generate_simple_cookie(session):
    # Get csrftoken from the session cookies (if exists)
    csrftoken = session.cookies.get("csrftoken", "")
    if not csrftoken:
        # fallback: generate a random 64-char token if not in session
        csrftoken = ''.join(random.choices(string.ascii_letters + string.digits, k=64))

    # Create a fake sessionid (32 chars of letters + digits)
    sessionid = ''.join(random.choices(string.ascii_lowercase + string.digits, k=32))

    cookie_string = f"csrftoken={csrftoken}; sessionid={sessionid}"
    return cookie_string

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
def update_active_jobs():
    cursor = jc_jobs.find(
        {
            "source": 'Instahyre',
            '$or': [
                {'is_active': {"$exists": False}},
                {'is_active': False}
            ]
        }
    ).batch_size(30)

    for doc in cursor:
        try:
            job_link = doc.get('job_link')
            if not job_link:
                log.warning(f"Skipping job {doc.get('_id')} (no job_link)")
                continue

            job_id_match = re.search(r'job\-(\d+)\-', job_link)
            if not job_id_match:
                log.warning(f"Skipping job {doc.get('_id')} (could not extract job_id)")
                continue

            job_id = job_id_match.group(1)

            # New session for each job
            session = get_session_with_retries()
            instahyre_headers['user-agent'] = get_random_user_agent()
            instahyre_headers['referer'] = 'https://www.instahyre.com/search-jobs'
            # Fetch extra details
            try:
                instahyre_headers['cookies'] = generate_full_cookie(session)
                instahyre_headers["x-csrftoken"] = session.cookies.get("csrftoken")
                extradetails = f"https://www.instahyre.com/api/v1/employer_public_jobs/{job_id}"

                response, _ = session_get_response(
                    'instahyre', session, extradetails, log,
                    headers=instahyre_headers, tout=30, json_response=True
                )
                session.close()
            except Exception as e:
                log.error(f"Failed to fetch extra details for {job_id}: {e}")
                continue

            if not response:
                log.warning(f"No extra details for {job_id}")
                continue

            keywords = response.get('agency_function_names', []) or []
            keywords2 = response.get('keywords') or []
            keywords.extend(keywords2)

            company_img = response.get('employer_profile_url', '')
            try:
                if upsert(jc_jobs,
                          {'_id': doc.get('_id'), 'company_img': {"$exists": False}},
                          {'company_img': company_img}):
                    log.info(f"Company logo added for {job_id}")
            except Exception as e:
                log.error(f"Failed to update company_img for {job_id}: {e}")

            workex_min = response.get('workex_min')
            workex_max = response.get('workex_max')
            if workex_min is None or workex_max is None:
                log.warning(f"No workex range for {job_id}")
                continue

            for experience in range(workex_min, workex_max + 1):
                exp_key = get_experience_key(experience)
                if exp_key is None:
                    continue
                for key in keywords:
                    try:
                        keyword_doc = jc_keywords.find_one({'keyword': key.lower()})
                        if keyword_doc:
                            job_alert_doc = {
                                'keyword': keyword_doc.get('_id'),
                                'job': job_id,
                                'experience': int(exp_key)
                            }
                            if safe_insert(jc_jobs_alerts, job_alert_doc, job_alert_doc):
                                log.info(f"Job alert added: {job_alert_doc}")
                        else:
                            keyword_doc_id = safe_insert(jc_keywords, {'keyword': key.lower()}, {'keyword': key.lower()})
                            if keyword_doc_id:
                                job_alert_doc = {
                                    'keyword': keyword_doc_id,
                                    'job': job_id,
                                    'experience': int(exp_key)
                                }
                                if safe_insert(jc_jobs_alerts, job_alert_doc, job_alert_doc):
                                    log.info(f"Job alert added: {job_alert_doc}")
                    except Exception as e:
                        log.error(f"Failed keyword insert for {job_id} / {key}: {e}")

        except Exception as outer_e:
            log.error(f"Unhandled error for job {doc.get('_id')}: {outer_e}")
            continue

    log.info("Finished updating active jobs.")

update_active_jobs()