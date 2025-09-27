# queue_helpers.py
from dotenv import load_dotenv
load_dotenv()
# queue_helpers.py
import pika
import json
import time
import os
import requests
from requests.auth import HTTPBasicAuth
from jc_scripts.core.logger import log

# ------------------------
# Config from ENV
# ------------------------
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "guest")
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", 5672))
RABBITMQ_MGMT_PORT = int(os.getenv("RABBITMQ_MGMT_PORT", 15672))

RABBITMQ_URL = f"amqp://{RABBITMQ_USER}:{RABBITMQ_PASS}@{RABBITMQ_HOST}:{RABBITMQ_PORT}/"


# ------------------------
# Utility: Connection Helper
# ------------------------
def get_connection(retries=5, delay=3):
    """
    Create a RabbitMQ connection with retry logic.
    """
    for attempt in range(1, retries + 1):
        try:
            return pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
        except Exception as e:
            log.error(f"RabbitMQ connection failed (attempt {attempt}/{retries}): {e}")
            if attempt < retries:
                time.sleep(delay)
            else:
                raise


# ------------------------
# RabbitMQ Consumer
# ------------------------
def consume_from_queue(queue_name="scraper_queue", rabbitmq_url="amqp://guest:guest@localhost:5672/", callback=None):
    """
    Start consuming messages from a RabbitMQ queue indefinitely.
    Auto-reconnects if connection is lost.
    """
    while True:
        try:
            connection = pika.BlockingConnection(pika.URLParameters(rabbitmq_url))
            channel = connection.channel()
            channel.queue_declare(queue=queue_name, durable=True)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue=queue_name, on_message_callback=callback, auto_ack=False)
            log.info(f" [*] Waiting for messages in {queue_name}. To exit press CTRL+C")
            channel.start_consuming()  # This will block until an error occurs
        except pika.exceptions.StreamLostError:
            log.warning("[!] Connection lost. Reconnecting in 5 seconds...")
            time.sleep(5)
        except KeyboardInterrupt:
            log.info("[*] Consumer stopped by user.")
            break
        except Exception as e:
            log.error(f"[!] Unexpected error: {e}. Reconnecting in 5 seconds...")
            time.sleep(5)
        finally:
            try:
                if connection.is_open:
                    connection.close()
            except:
                pass

# ------------------------
# RabbitMQ Publisher
# ------------------------
def publish_to_queue(queue_name, message):
    """
    Publish a JSON message to a RabbitMQ queue.
    """
    connection = get_connection()
    channel = connection.channel()
    channel.queue_declare(queue=queue_name, durable=True)

    body = json.dumps(message)
    channel.basic_publish(
        exchange='',
        routing_key=queue_name,
        body=body,
        properties=pika.BasicProperties(delivery_mode=2)  # persistent
    )
    log.info(f"[x] Message sent to queue {queue_name}: {message}")
    connection.close()


# ------------------------
# Queue Monitoring
# ------------------------
def get_queue_message_count(queue_name):
    """
    Returns the number of messages ready in the queue.
    """
    connection = get_connection()
    channel = connection.channel()
    q = channel.queue_declare(queue=queue_name, durable=True, passive=True)
    message_count = q.method.message_count
    connection.close()
    return message_count


def get_consumer_count(queue_name):
    """
    Returns the number of consumers attached to the queue.
    """
    connection = get_connection()
    channel = connection.channel()
    q = channel.queue_declare(queue=queue_name, durable=True, passive=True)
    consumer_count = q.method.consumer_count
    connection.close()
    return consumer_count


def consumption_rate(queue_name, interval=600):
    """
    Calculate approximate messages consumed per second over a given interval.
    """
    count1 = get_queue_message_count(queue_name)
    time.sleep(interval)
    count2 = get_queue_message_count(queue_name)
    return (count1 - count2) / interval


def get_queue_info(queue_name):
    """
    Fetch detailed queue info using RabbitMQ Management API.
    """
    url = f"http://{RABBITMQ_HOST}:{RABBITMQ_MGMT_PORT}/api/queues/%2F/{queue_name}"
    try:
        r = requests.get(url, auth=HTTPBasicAuth(RABBITMQ_USER, RABBITMQ_PASS))
        if r.status_code == 200:
            return r.json()
        else:
            log.error(f"Failed to fetch queue info. Status: {r.status_code}")
            return None
    except Exception as e:
        log.error(f"Error connecting to RabbitMQ Management API: {e}")
        return None
