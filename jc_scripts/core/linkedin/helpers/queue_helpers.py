# queue_helpers.py

from dotenv import load_dotenv
import pika
import json
import time
import os
import sys
import requests
from requests.auth import HTTPBasicAuth
import logging
import threading
from concurrent.futures import ThreadPoolExecutor
import atexit # <--- NEW IMPORT for clean shutdown

# Standard logger setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-7s | %(funcName)s() | %(message)s')
log = logging.getLogger(__name__)

load_dotenv()

# ------------------------
# Config from ENV
# ------------------------
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "guest")
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", 5672))
RABBITMQ_MGMT_PORT = int(os.getenv("RABBITMQ_MGMT_PORT", 15672))

RABBITMQ_URL = f"amqp://{RABBITMQ_USER}:{RABBITMQ_PASS}@{RABBITMQ_HOST}:{RABBITMQ_PORT}/"

# Global executor for running blocking tasks
worker_executor = ThreadPoolExecutor(max_workers=1)

# ------------------------
# Utility: Connection Helper (Unchanged)
# ------------------------
def get_connection(retries=5, delay=5, heartbeat=30, blocked_connection_timeout=120):
    """
    Create a RabbitMQ connection with retry logic and heartbeats.
    """
    for attempt in range(1, retries + 1):
        try:
            params = pika.URLParameters(RABBITMQ_URL)
            params.heartbeat = heartbeat
            params.blocked_connection_timeout = blocked_connection_timeout
            log.info(f"Attempting to connect to RabbitMQ (attempt {attempt}/{retries})...")
            connection = pika.BlockingConnection(params) 
            log.info("RabbitMQ connection successful.")
            return connection
        except pika.exceptions.AMQPConnectionError as e:
            log.error(f"RabbitMQ connection failed: {e}")
            if attempt < retries:
                log.info(f"Retrying in {delay} seconds...")
                time.sleep(delay)
            else:
                log.critical("Could not connect to RabbitMQ after all retries.")
                raise

# ------------------------
# Persistent Publisher (NEW CLASS)
# ------------------------
class PersistentPublisher:
    """Manages a single, persistent Pika connection and channel for publishing."""
    
    def __init__(self):
        self._connection = None
        self._channel = None
        self._lock = threading.Lock()

    def connect(self):
        if self._connection and self._connection.is_open:
            return
        
        with self._lock:
            try:
                self._connection = get_connection()
                self._channel = self._connection.channel()
                log.info("PersistentPublisher connected and channel created.")
            except Exception as e:
                log.error(f"Failed to establish persistent connection: {e}")
                self._connection = None
                self._channel = None
                raise

    def publish(self, queue_name, message):
        self.connect() # Ensure connection is open
        
        if not self._channel or not self._channel.is_open:
            raise pika.exceptions.ChannelClosedByBroker(504, "Channel not open for publishing")

        self._channel.queue_declare(queue=queue_name, durable=True)
        body = json.dumps(message)
        
        # Use a lock during the actual publish to ensure thread safety
        with self._lock:
            self._channel.basic_publish(
                exchange='',
                routing_key=queue_name,
                body=body,
                properties=pika.BasicProperties(delivery_mode=pika.spec.PERSISTENT_DELIVERY_MODE)
            )
        log.info(f"[x] Message sent to queue '{queue_name}' via persistent connection.")

    def close(self):
        with self._lock:
            if self._channel and self._channel.is_open:
                self._channel.close()
            if self._connection and self._connection.is_open:
                self._connection.close()
                log.info("PersistentPublisher connection closed cleanly.")

# Global instance of the publisher
_global_publisher = PersistentPublisher()

# Register the shutdown method to run on exit (e.g., after Ctrl+C is pressed)
def shutdown_publisher():
    """Function to gracefully close the publisher connection on program exit."""
    _global_publisher.close()

# The atexit module ensures this runs upon normal program termination or KeyboardInterrupt
atexit.register(shutdown_publisher)

# ------------------------
# RabbitMQ Publisher (MODIFIED)
# ------------------------
def publish_to_queue(queue_name, message):
    """
    Publish a JSON message using the single, long-lived publisher connection.
    """
    try:
        _global_publisher.publish(queue_name, message)
    except Exception as e:
        log.error(f"Failed to publish to queue '{queue_name}': {e}")
        # Re-raise the exception if you want calling code to handle failure
        # raise


# ------------------------
# RabbitMQ Consumer (Unchanged from previous solution)
# ------------------------
def execute_blocking_task(ch, method, properties, body):
    # This should be defined in the script that imports queue_helpers
    # Placeholder implementation just for completeness:
    log.info(f"Worker thread started processing message: {body[:30]}...")
    time.sleep(15) 
    ch.basic_ack(method.delivery_tag)
    log.info(f"Worker thread finished and message acknowledged.")


def consume_from_queue(queue_name="scraper_queue", callback=None, heartbeat_interval=300):
    """
    Start consuming messages from a RabbitMQ queue indefinitely.
    Uses ThreadPoolExecutor to offload blocking work and keep the Pika thread alive.
    """
    
    # Internal callback to manage thread submission
    def _thread_managing_callback(ch, method, properties, body):
        worker_executor.submit(callback or execute_blocking_task, ch, method, properties, body)
        
    while True:
        connection = None
        try:
            connection = get_connection(heartbeat=30, blocked_connection_timeout=120)
            channel = connection.channel()
            channel.queue_declare(queue=queue_name, durable=True)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(
                queue=queue_name,
                on_message_callback=_thread_managing_callback,
                auto_ack=False
            )

            log.info(f"[*] Waiting for messages in '{queue_name}'. Pika I/O loop is now active.")
            
            # THE HEARTBEAT FIX: Keep the main Pika thread responsive
            while channel.is_open:
                connection.process_data_events() 
                time.sleep(1)

        except (pika.exceptions.StreamLostError, pika.exceptions.AMQPConnectionError, ConnectionAbortedError) as e:
            log.warning(f"[!] Connection lost or failed: {e}. Reconnecting in 5 seconds...")
            time.sleep(5)
        except KeyboardInterrupt:
            log.info("[*] Consumer stopped by user. Shutting down worker executor...")
            worker_executor.shutdown(wait=False)
            break
        except Exception as e:
            log.error(f"[!] Unexpected error: {e}. Reconnecting in 5 seconds...")
            time.sleep(5)
        finally:
            if connection and connection.is_open:
                try:
                    connection.close()
                    log.info("Consumer connection closed cleanly.")
                    sys.exit(0)
                except Exception as e:
                    log.error(f"Error closing consumer connection: {e}")
                    sys.exit(1)

# ------------------------
# Queue Monitoring (Unchanged)
# ------------------------
def get_queue_message_count(queue_name):
    connection = None
    try:
        connection = get_connection()
        channel = connection.channel()
        q = channel.queue_declare(queue=queue_name, durable=True, passive=True)
        message_count = q.method.message_count
        return message_count
    except Exception as e:
        log.error(f"Could not get message count for queue '{queue_name}': {e}")
        return None
    finally:
        if connection and connection.is_open:
            connection.close()

def get_queue_info(queue_name):
    api_url = f"http://{RABBITMQ_HOST}:{RABBITMQ_MGMT_PORT}/api/queues/%2F/{queue_name}"
    try:
        response = requests.get(
            api_url,
            auth=HTTPBasicAuth(RABBITMQ_USER, RABBITMQ_PASS),
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        log.error(f"Error connecting to RabbitMQ Management API: {e}")
        return None