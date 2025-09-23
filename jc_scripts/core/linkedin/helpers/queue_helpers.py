import pika
import time
import os
from bson import json_util as json
import jc_scripts
from jc_scripts.core.logger import log
from datetime import datetime

ENVIRONMENT = os.environ.get("ENVIRONMENT", "PRODUCTION")
TESTING_PREFIX = os.environ.get("TESTING_PREFIX", "")
VIRTUAL_HOST = f"JOBSCONFIRMED_test{TESTING_PREFIX}" if ENVIRONMENT == "TEST" else "/"

DEFAULT_HEARTBEAT = 90

connection_params = dict(
    host=os.environ.get("RABBITMQ_HOST", "rabbitmq"),
    port=int(os.environ.get("RABBITMQ_PORT", "5672")),
    heartbeat=DEFAULT_HEARTBEAT * 2,
)

if ENVIRONMENT == "TEST":
    connection_params.update({"virtual_host": VIRTUAL_HOST})

connection = pika.BlockingConnection(pika.ConnectionParameters(**connection_params))
channel = connection.channel()
channel.confirm_delivery()
channel.exchange_declare(exchange="notifications", exchange_type="fanout", durable=True)

channel_accessed_time = datetime.now()
queues_declared = set()
exchanges_declared = set()

# ---------------------------------------------------
# Queue declaration helpers
# ---------------------------------------------------
def ensure_queue(queue_name, arguments=None):
    global queues_declared
    if queue_name not in queues_declared:
        channel.queue_declare(queue=queue_name, durable=True, arguments=arguments)
        queues_declared.add(queue_name)


def ensure_exchange(exchange):
    global exchanges_declared
    if exchange not in exchanges_declared:
        channel.exchange_declare(exchange=exchange, exchange_type="fanout", durable=True)
        exchanges_declared.add(exchange)


# ---------------------------------------------------
# Queue status & consumption rate
# ---------------------------------------------------
queue_stats_cache = {}  # {queue_name: (timestamp, message_count)}

def get_status_of_queue(queue_name):
    """Return current status of a queue (consumer_count, message_count)."""
    ensure_queue(queue_name)
    queue = channel.queue_declare(queue=queue_name, passive=True)
    return {
        "consumer_count": queue.method.consumer_count,
        "message_count": queue.method.message_count,
    }


def get_queue_consumption_rate(queue_name):
    """
    Calculate approximate consumption rate (messages/sec).
    It samples queue length over time and computes delta.
    """
    now = time.time()
    stats = get_status_of_queue(queue_name)
    msg_count = stats["message_count"]

    if queue_name in queue_stats_cache:
        last_time, last_count = queue_stats_cache[queue_name]
        delta_time = now - last_time
        delta_count = last_count - msg_count  # messages consumed
        rate = delta_count / delta_time if delta_time > 0 else 0
    else:
        rate = 0

    queue_stats_cache[queue_name] = (now, msg_count)
    return rate


# ---------------------------------------------------
# Queueing functions
# ---------------------------------------------------
def queue_company_name(company_name: str, priority: str = "normal"):
    """
    Queue a company name into RabbitMQ.
    - priority="high" -> goes to 'first_companies'
    - otherwise -> goes to 'companies'
    """
    queue_name = "first_companies" if priority == "high" else "companies"
    ensure_queue(queue_name, arguments={"x-max-priority": 10})

    message_body = {"company": company_name, "timestamp": time.time()}
    priority_value = 10 if priority == "high" else 5

    channel.basic_publish(
        exchange="",
        routing_key=queue_name,
        body=json.dumps(message_body),
        properties=pika.BasicProperties(delivery_mode=2, priority=priority_value),
    )
    log.info(f"Queued company '{company_name}' into '{queue_name}' with priority={priority_value}")


def queue_message(queue_name, message, exchange="", properties=None, arguments=None, json_dumps=True, prop_queue_name=None):
    """Generic queueing function with support for priority and re-connects."""
    global channel_accessed_time, connection, channel

    if json_dumps:
        message = json.dumps(message)

    # reconnect if channel is stale
    if (datetime.now() - channel_accessed_time).seconds >= DEFAULT_HEARTBEAT:
        connection = pika.BlockingConnection(pika.ConnectionParameters(**connection_params))
        channel = connection.channel()
        channel.confirm_delivery()

    ensure_queue(queue_name, arguments)
    if exchange:
        ensure_exchange(exchange)

    if not properties:
        properties = {"delivery_mode": 2}
    elif "delivery_mode" not in properties:
        properties["delivery_mode"] = 2

    routing_key_queue = prop_queue_name or queue_name

    channel.basic_publish(
        exchange=exchange,
        routing_key=routing_key_queue,
        body=message,
        properties=pika.BasicProperties(**properties),
    )
    channel_accessed_time = datetime.now()


# ---------------------------------------------------
# Priority-aware interleaving
# ---------------------------------------------------
def queue_companies_interleaved(companies, high_priority_every=3):
    """
    Insert companies into queues interleaved by priority.
    Example: 1 high priority after every 3 normal.
    """
    for i, company in enumerate(companies, 1):
        if i % high_priority_every == 0:
            queue_company_name(company, priority="high")
        else:
            queue_company_name(company, priority="normal")


# ---------------------------------------------------
# Notification / updation helpers
# ---------------------------------------------------
def queue_message_for_updation(queue_name, messages, priority, source=None, other_args=True):
    if other_args:
        ensure_queue(queue_name, arguments=jc_scripts.PRIORITY_QUEUE)
    if source and source in jc_scripts.UPDATES_SOURCE_PRIORITY:
        priority = jc_scripts.UPDATES_SOURCE_PRIORITY[source]

    for message_body in messages:
        if "company" in message_body:
            global log
            log = log.bind(**message_body)
        if "options" not in message_body:
            message_body["options"] = {}
        message_body["options"]["source"] = source
        channel.basic_publish(
            exchange="",
            routing_key=queue_name,
            body=json.dumps(message_body),
            properties=pika.BasicProperties(delivery_mode=2, priority=priority),
        )


def send_notification_message(notification):
    queue_message(queue_name="", message=notification, exchange="notifications")


def push_notification(notification, company, updated_companies):
    notification.update(company)
    notification_wrapper = {
        "time": time.time(),
        "notification": json.dumps(notification),
        "type": "company",
        "updated_companies": updated_companies,
    }
    send_notification_message(notification_wrapper)


def consume_from_queue(queue_name="scraper_queue", rabbitmq_url="amqp://guest:guest@localhost:5672/", callback=None):
    connection = pika.BlockingConnection(pika.URLParameters(rabbitmq_url))
    channel = connection.channel()
    channel.queue_declare(queue=queue_name, durable=True)
    channel.basic_qos(prefetch_count=1)  # Fair dispatch
    channel.basic_consume(queue=queue_name, on_message_callback=callback, auto_ack=True)
    log.info(f" [*] Waiting for messages in {queue_name}. To exit press CTRL+C")
    channel.start_consuming()