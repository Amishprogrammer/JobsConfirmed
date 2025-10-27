import time
import pytz
from datetime import datetime
from bson import ObjectId
from jc_scripts.core.linkedin.helpers.queue_helpers import publish_to_queue
from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.logger import log

companies_coll = get_jc_collection('jobsconfirmed', 'companies')

companies = companies_coll.find(
    {
        "_id": {"$gt": ObjectId("68dc0fa3527fae49e2f01317")},
        "company_link": {"$exists": True}
    },
    {"_id": 1, "company_name": 1, "company_link": 1}
)

for company in companies:
    message = {
        "_id": str(company["_id"]),
        "url": company["company_link"]
    }
    publish_to_queue("companies_queue", message)
    log.info(f"Queued: {message}")
    # time.sleep(86400)
