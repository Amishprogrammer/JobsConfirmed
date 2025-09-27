from jc_scripts.core.linkedin.helpers.queue_helpers import publish_to_queue

message = "q-energy-solutions-se"
publish_to_queue("companies_queue", message)
