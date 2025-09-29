from jc_scripts.core.linkedin.helpers.queue_helpers import publish_to_queue
from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.logger import log

companies = get_jc_collection('jobsconfirmed', 'companies')

companies = companies.find({"company_link":{"$exists":True}}, {"_id": 1, "company_name": 1, "company_link":1}).sort("_id",-1)

for company in companies:
    company_id = company["_id"]
    company_name = company["company_name"]
    company_link = company.get("company_link")

    message = {
        "_id": str(company_id),
        "url": company_link
    }
    publish_to_queue("companies_queue", message)
    log.info(f"Queued: {message}")
