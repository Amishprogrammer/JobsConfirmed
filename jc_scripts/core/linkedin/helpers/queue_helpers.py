# queue_helpers.py
import pika
import json
import time
from jc_scripts.core.logger import log
import requests
from requests.auth import HTTPBasicAuth

# ------------------------
# RabbitMQ Consumer
# ------------------------
def consume_from_queue(queue_name="scraper_queue", rabbitmq_url="amqp://guest:guest@localhost:5672/", callback=None):
    """
    Start consuming messages from a RabbitMQ queue.
    """
    connection = pika.BlockingConnection(pika.URLParameters(rabbitmq_url))
    channel = connection.channel()
    channel.queue_declare(queue=queue_name, durable=True)
    channel.basic_qos(prefetch_count=1)  # Fair dispatch
    channel.basic_consume(queue=queue_name, on_message_callback=callback, auto_ack=False)
    log.info(f" [*] Waiting for messages in {queue_name}. To exit press CTRL+C")
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        log.info("Consumer stopped by user.")
        channel.stop_consuming()
    finally:
        connection.close()


# ------------------------
# RabbitMQ Publisher
# ------------------------
def publish_to_queue(queue_name, message, rabbitmq_url="amqp://guest:guest@localhost:5672/"):
    """
    Publish a JSON message to a RabbitMQ queue.
    """
    connection = pika.BlockingConnection(pika.URLParameters(rabbitmq_url))
    channel = connection.channel()
    channel.queue_declare(queue=queue_name, durable=True)
    body = json.dumps(message)
    channel.basic_publish(
        exchange='',
        routing_key=queue_name,
        body=body,
        properties=pika.BasicProperties(
            delivery_mode=2,  # make message persistent
        )
    )
    log.info(f"[x] Message sent to queue {queue_name}: {message}")
    connection.close()


# ------------------------
# Queue Monitoring
# ------------------------
def get_queue_message_count(queue_name, rabbitmq_url="amqp://guest:guest@localhost:5672/"):
    """
    Returns the number of messages ready in the queue.
    """
    connection = pika.BlockingConnection(pika.URLParameters(rabbitmq_url))
    channel = connection.channel()
    q = channel.queue_declare(queue=queue_name, durable=True, passive=True)
    message_count = q.method.message_count
    connection.close()
    return message_count


def get_consumer_count(queue_name, rabbitmq_url="amqp://guest:guest@localhost:5672/"):
    """
    Returns the number of consumers attached to the queue.
    """
    connection = pika.BlockingConnection(pika.URLParameters(rabbitmq_url))
    channel = connection.channel()
    q = channel.queue_declare(queue=queue_name, durable=True, passive=True)
    consumer_count = q.method.consumer_count
    connection.close()
    return consumer_count


def consumption_rate(queue_name, interval=600, rabbitmq_url="amqp://guest:guest@localhost:5672/"):
    """
    Calculate approximate messages consumed per second over a given interval.
    """
    count1 = get_queue_message_count(queue_name, rabbitmq_url)
    time.sleep(interval)
    count2 = get_queue_message_count(queue_name, rabbitmq_url)
    rate = (count1 - count2) / interval
    return rate


def get_queue_info(queue_name, host="localhost", port=15672, user="guest", password="guest"):
    """
    Fetch detailed queue info using RabbitMQ Management API.
    Returns a dict or None.
    """
    url = f"http://{host}:{port}/api/queues/%2F/{queue_name}"
    try:
        r = requests.get(url, auth=HTTPBasicAuth(user, password))
        if r.status_code == 200:
            return r.json()
        else:
            log.error(f"Failed to fetch queue info. Status: {r.status_code}")
            return None
    except Exception as e:
        log.error(f"Error connecting to RabbitMQ Management API: {e}")
        return None
