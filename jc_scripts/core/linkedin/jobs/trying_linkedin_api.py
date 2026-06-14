from datetime import datetime
from bs4 import BeautifulSoup
import time
from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, safe_insert, upsert
from jc_scripts.core.insthyre.helpers.request_helpers import (get_session_with_retries, get_random_user_agent,
    session_get_response, session_get_response_with_post_method)

jc_keywords = get_jc_collection('jobsconfirmed','keywords')
jc_jobs =  get_jc_collection('jobsconfirmed', 'jobs')
jc_jobs_alerts = get_jc_collection('jobsconfirmed', 'jobalerts')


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
        base_url = f"https://www.linkedin.com"
        search_url = f"https://www.linkedin.com/voyager/api/voyagerJobsDashJobCards"
        next_link = 'hehe'
        session = get_session_with_retries()
        meta_data = {}
        count = 0
        headers = {
                    'accept': 'application/vnd.linkedin.normalized+json+2.1',
                    'accept-encoding': 'gzip, deflate, br, zstd',
                    'accept-language': 'en-US,en;q=0.6',
                    'csrf-token': 'ajax:2184346193905099881',
                    'priority': 'u=1, i',
                    'referer': f'https://www.linkedin.com/jobs/search/?currentJobId=4309104385&keywords={keywords}&origin=SWITCH_SEARCH_VERTICAL&start=25',
                    'sec-ch-ua': '"Chromium";v="140", "Not=A?Brand";v="24", "Brave";v="140"',
                    'sec-ch-ua-mobile': '?0',
                    'sec-ch-ua-platform': '"Windows"',
                    'sec-fetch-dest': 'empty',
                    'sec-fetch-mode': 'cors',
                    'sec-fetch-site': 'same-origin',
                    'sec-gpc': '1',
                    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36',
                    'x-li-lang': 'en_US',
                    'x-li-page-instance': 'urn:li:page:d_flagship3_search_srp_jobs;+8SCSt8EQQe2CZ5mzsWQew==',
                    'x-li-pem-metadata': 'Voyager - Careers - Jobs Search=jobs-search-results,Voyager - Careers - Critical - careers-api=jobs-search-results',
                    'x-li-prefetch': '1',
                    'x-li-track': '{"clientVersion":"1.13.39553","mpVersion":"1.13.39553","osName":"web","timezoneOffset":5.5,"timezone":"Asia/Calcutta","deviceFormFactor":"DESKTOP","mpName":"voyager-web","displayDensity":1,"displayWidth":2560,"displayHeight":1440}',
                    'x-restli-protocol-version': '2.0.0'
                    }
        start = count + 25
        while next_link:
            payload = {
                "decorationId": "com.linkedin.voyager.dash.deco.jobs.search.JobSearchCardsCollection-220",
                "count": f"{count}",
                "q": "jobSearch",
                "query": f"(origin:SWITCH_SEARCH_VERTICAL,keywords:{keywords},spellCorrectionEnabled:true)",
                "start": f"{start}"
                }
            if next_link == 'hehe':
                response, _ = session_get_response('linkedin',session, search_url, log, headers=headers, params=payload, tout=30,json_response=True, rate=0.02)
            else:
                response, _ = session_get_response('linkedin', session, search_url, log, headers=headers, params=payload, tout=30,json_response=True, rate=0.02)

            meta_data = response.get('meta','')
            for job_details in response.get('objects'):
                job_doc = {}
                job_doc['job_title'] = job_details.get('title')
                job_doc['job_link'] = job_details.get('public_url')
                job_doc['location'] = job_details.get('locations')
                job_doc['source'] = 'Linkedin'
                job_doc['company'] = job_details.get('employer',{}).get('company_name','').lower()
                job_id = safe_insert(jc_jobs,{'job_link':job_doc.get('job_link')}, job_doc)
                if not job_id:
                    existing = jc_jobs.find_one({'job_link':job_doc.get('job_link')})
                    if not existing:
                        log.error(f"LinkedIn job vanished post-insert: {job_doc.get('job_link')}")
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
            if meta_data:
                next_link = meta_data.get('next')
                if next_link:
                    search_url = base_url + meta_data.get('next','')


if __name__ == "__main__":
    collect_job_links_to_db(keywords="sales")
