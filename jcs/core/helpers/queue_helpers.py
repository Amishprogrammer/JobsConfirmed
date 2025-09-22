import pika
import time
import os

from bson import json_util as json
import jcs
from jcs.core.logger import log
from datetime import datetime

ENVIRONMENT = os.environ.get("ENVIRONMENT", "PRODUCTION")
TESTING_PREFIX = os.environ.get("TESTING_PREFIX", "")
VIRTUAL_HOST = f"provakil_test{TESTING_PREFIX}" if ENVIRONMENT == "TEST" else "/"

DEFAULT_HEARTBEAT = 90

connection_params = dict(
host=os.environ.get('RABBITMQ_HOST', 'rabbitmq'),
port=os.environ.get('RABBITMQ_PORT', '5672'),
heartbeat=DEFAULT_HEARTBEAT*2
)

if ENVIRONMENT == "TEST":
    connection_params.update({"virtual_host" : VIRTUAL_HOST})

connection = pika.BlockingConnection(pika.ConnectionParameters(**connection_params))

channel = connection.channel()
channel.confirm_delivery()
channel.exchange_declare(exchange='notifications', exchange_type='fanout', durable=True)
channel_accessed_time = datetime.now()
queues_declared = set()
exchanges_declared = set()

def get_status_of_queue(queue_name, priority_queue=False, for_search_queue=None):
    queue_args = {
        "queue": queue_name,
        "durable": True
    }
    if priority_queue:
        queue_args['arguments'] = jcs.SEARCH_PRIORITY_QUEUE if for_search_queue else jcs.PRIORITY_QUEUE

    queue = channel.queue_declare(**queue_args)
    data = {}
    if queue:
        data['consumer_count'] = queue.method.consumer_count
        data['message_count'] = queue.method.message_count
    return data


def queue_message_for_updation(
    queue_name, messages, priority,
    source=None, other_args=True):
    if other_args:
        channel.queue_declare(
        queue=queue_name, durable=True, arguments=jcs.PRIORITY_QUEUE
        )
    if source and source in jcs.UPDATES_SOURCE_PRIORITY:
        priority = jcs.UPDATES_SOURCE_PRIORITY[source]

    for message_body in messages:
        if ("company" in message_body):
            global log
            log = log.bind(**message_body)
        if "options" not in message_body:
            message_body['options'] = {}
        message_body['options']['source'] = source
        channel.basic_publish(exchange='',
                                routing_key=queue_name,
                                body=json.dumps(message_body),
                                properties=pika.BasicProperties(delivery_mode=2, priority=priority))
    return


def send_notification_message(notification):
    queue_message(queue_name="", message=notification, exchange="notifications")


def push_notification(notification, company, updated_companies):
    notification.update(company)
    notification_wrapper = {
        'time': time.time(),
        'notification': json.dumps(notification),
        'type': 'company',
        'updated_companies': updated_companies
    }
    send_notification_message(notification_wrapper)
    return


def queue_message(queue_name, message, exchange="", properties=None, arguments=None, json_dumps=True, prop_queue_name=None):
    global channel_accessed_time
    global connection
    global channel
    global queues_declared
    global exchanges_declared

    if json_dumps :
        message = json.dumps(message)

    if (datetime.now() - channel_accessed_time).seconds >= DEFAULT_HEARTBEAT:
        local_connection_params = dict(
            host=os.environ.get('RABBITMQ_HOST', 'rabbitmq'),
            port=os.environ.get('RABBITMQ_PORT', '5672'),
            heartbeat=DEFAULT_HEARTBEAT*2)

        if ENVIRONMENT == "TEST":
            local_connection_params.update({"virtual_host" : VIRTUAL_HOST})

        connection = pika.BlockingConnection(pika.ConnectionParameters(**local_connection_params))
        channel = connection.channel()
        channel.confirm_delivery()

    # check in set and declare
    if queue_name and queue_name not in queues_declared:
        channel.queue_declare(queue=queue_name, durable=True, arguments=arguments)
        queues_declared.add(queue_name)
    if exchange and exchange not in exchanges_declared:
        channel.exchange_declare(exchange=exchange, exchange_type='fanout', durable=True)
        exchanges_declared.add(exchange)

    if not properties:
        properties = {'delivery_mode': 2}
    elif properties and 'delivery_mode' not in properties:
        properties['delivery_mode'] = 2

    if prop_queue_name:
        routing_key_queue = prop_queue_name
    else:
        routing_key_queue = queue_name

    channel.basic_publish(exchange=exchange, routing_key=routing_key_queue,
                body=message,
                properties=pika.BasicProperties(**properties))
    channel_accessed_time = datetime.now()