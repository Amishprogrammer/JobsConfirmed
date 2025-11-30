import time
import pytz
from datetime import datetime
from bson import ObjectId
from jc_scripts.core.linkedin.helpers.queue_helpers import RabbitPublisher, get_status_of_queue
from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.logger import log

# companies_coll = get_jc_collection('jobsconfirmed', 'companies')

# companies = companies_coll.find(
#     {
#         "employees": {"$exists": False},
#         "company_link": {"$exists": True}
#     },
#     {"_id": 1, "company_name": 1, "company_link": 1}
# )
# count = 0
publisher = RabbitPublisher()
# for company in companies:
#     count += 1
#     message = {
#         "_id": str(company["_id"]),
#         "url": company["company_link"]
#     }
#     publisher.queue_message("companies_queue", message)
#     print("Companies queued: ",count)
#     log.info(f"Queued: {message}")
    # time.sleep(86400)

jc_keywords = get_jc_collection('jobsconfirmed', 'keywords')
jc_keyword_college = get_jc_collection('jobsconfirmed', 'keywordcollegerelations')

queue_name = 'scraper_queue'

# status = get_status_of_queue(queue_name)
# count = status.get('message_count', 0)
count = 0
for key in jc_keyword_college.find():
    keyword = jc_keywords.find_one({'_id': key.get('keyword')})
    if keyword:
        upsert(jc_keywords, {'keyword': keyword.get('keyword')}, {'keyword': keyword.get('keyword'), 'linkedin_page':0})
        count += 1
        publisher.queue_message(queue_name,  {'keyword': keyword.get('keyword')})
        log.info(f"Queued ({count}): {keyword.get('keyword')}")