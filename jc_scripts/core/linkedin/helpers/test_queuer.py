"""Ad-hoc keyword queuer for the (orphan) `scraper_queue`.

Reads `keywordcollegerelations` → `keywords`, publishes each as
`{"keyword": <text>}` to `scraper_queue`. No consumer wired in current
codebase — useful as a manual seeding tool.

Guarded under __main__ so importing the module no longer publishes.
"""

from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.linkedin.helpers.queue_helpers import RabbitPublisher
from jc_scripts.core.logger import log


QUEUE_NAME = "scraper_queue"


def queue_keywords_to_scraper_queue() -> dict:
    publisher = RabbitPublisher()
    jc_keywords = get_jc_collection("jobsconfirmed", "keywords")
    jc_keyword_college = get_jc_collection("jobsconfirmed", "keywordcollegerelations")

    count = 0
    skipped = 0
    for rel in jc_keyword_college.find():
        keyword_doc = jc_keywords.find_one({"_id": rel.get("keyword")})
        if not keyword_doc:
            skipped += 1
            continue
        keyword_text = keyword_doc.get("keyword")
        upsert(
            jc_keywords,
            {"keyword": keyword_text},
            {"keyword": keyword_text, "linkedin_page": 0},
        )
        count += 1
        publisher.queue_message(QUEUE_NAME, {"keyword": keyword_text})
        log.info(f"Queued ({count}): {keyword_text}")
    return {"queued": count, "skipped": skipped}


if __name__ == "__main__":
    queue_keywords_to_scraper_queue()
