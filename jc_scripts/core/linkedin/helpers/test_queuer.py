from jc_scripts.core.linkedin.helpers.queue_helpers import publish_to_queue

message = {"keyword": "python developer", "latest": True, "under10": False}
publish_to_queue("scraper_queue", message)
