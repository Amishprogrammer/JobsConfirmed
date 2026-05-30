import os
import time
from datetime import datetime
import pika
import json as std_json
from bson import json_util

from jc_scripts.core.logger import log
from jc_scripts.core.debug import debug_event, is_enabled as _debug_enabled, new_run as _new_run

DEFAULT_HEARTBEAT = 90
ENVIRONMENT = os.environ.get("ENVIRONMENT", "PRODUCTION")
TESTING_PREFIX = os.environ.get("TESTING_PREFIX", "")
VIRTUAL_HOST = f"provakil_test{TESTING_PREFIX}" if ENVIRONMENT == "TEST" else "/"

RABBIT_HOST = os.environ.get('RABBITMQ_HOST', 'localhost')
RABBIT_PORT = int(os.environ.get('RABBITMQ_PORT', '5672'))

connection_params = dict(
    host=RABBIT_HOST, port=RABBIT_PORT,
    heartbeat=DEFAULT_HEARTBEAT * 2
)
if ENVIRONMENT == "TEST":
    connection_params["virtual_host"] = VIRTUAL_HOST


class RabbitPublisher:
    def __init__(self):
        self._connection = None
        self._channel = None
        self._queues_declared = set()
        self._exchanges_declared = set()
        self._last_used = datetime.now()
        self._debug_run = _new_run("publisher") if _debug_enabled() else None

    def _connect(self):
        try:
            self._connection = pika.BlockingConnection(pika.ConnectionParameters(**connection_params))
            self._channel = self._connection.channel()
            self._channel.confirm_delivery()
            self._exchanges_declared = set()
            self._queues_declared = set()
            self._last_used = datetime.now()
        except Exception as e:
            log.error(f"Failed to connect to RabbitMQ: {e}")
            # If channel setup failed but TCP connection succeeded, close it
            # to avoid a leaked socket.
            try:
                if self._connection and self._connection.is_open:
                    self._connection.close()
            except Exception:
                pass
            self._connection = None
            self._channel = None
            raise

    def _maybe_reconnect(self):
        now = datetime.now()
        # If connection is missing or heartbeat interval exceeded, reconnect
        if (not self._connection or not self._connection.is_open
            or not self._channel or not self._channel.is_open
            or (now - self._last_used).total_seconds() > DEFAULT_HEARTBEAT):
            try:
                if self._connection and self._connection.is_open:
                    self._connection.close()
            except Exception as e:
                log.warning(f"Error closing old connection: {e}")
            self._connect()
        else:
            self._last_used = now

    def queue_message(
        self, queue_name, message, exchange="", properties=None, arguments=None,
        json_dumps=True, prop_queue_name=None, declare_queue=True, declare_exchange=False,
        priority_queue_args=None
    ):
        self._maybe_reconnect()

        # Prepare message with BSON JSON if needed
        if json_dumps:
            payload = json_util.dumps(message)
        else:
            payload = message

        # Setup queue and/or exchange if needed
        if declare_queue and queue_name and queue_name not in self._queues_declared:
            self._channel.queue_declare(
                queue=queue_name, durable=True, arguments=arguments or priority_queue_args
            )
            self._queues_declared.add(queue_name)
        if declare_exchange and exchange and exchange not in self._exchanges_declared:
            self._channel.exchange_declare(
                exchange=exchange, exchange_type='fanout', durable=True
            )
            self._exchanges_declared.add(exchange)

        # Routing
        routing_key = prop_queue_name or queue_name

        # Properties
        pika_properties = pika.BasicProperties(
            **(properties if properties else {'delivery_mode': 2})
        )

        # Publish
        self._channel.basic_publish(
            exchange=exchange,
            routing_key=routing_key,
            body=payload,
            properties=pika_properties
        )
        debug_event(self._debug_run, "published",
                    queue=queue_name, exchange=exchange,
                    routing_key=routing_key,
                    body_len=(len(payload) if payload else 0))

        self._last_used = datetime.now()

    def send_notification(self, notification):
        self.queue_message(
            queue_name="", message=notification,
            exchange="notifications", declare_queue=False, declare_exchange=True
        )

# Usage singleton
_rabbit_publisher = RabbitPublisher()

def queue_message_for_updation(queue_name, messages, priority, source=None, other_args=True):
    for message_body in messages:
        # (validation logic etc.)
        if "options" not in message_body:
            message_body["options"] = {}
        message_body["options"]["source"] = source
        _rabbit_publisher.queue_message(
            queue_name=queue_name,
            message=message_body,
            properties={'delivery_mode': 2, 'priority': priority},
            arguments={"x-max-priority":5} if other_args else None,
            declare_queue=True,
            declare_exchange=False,
            json_dumps=True
        )

def push_notification(notification, case_nums, updated_cases):
    notification.update(case_nums[-1])
    notification_wrapper = {
        'time': time.time(),
        'notification': std_json.dumps(notification),
        'type': 'case',
        'updated_cases': updated_cases
    }
    _rabbit_publisher.send_notification(notification_wrapper)

def get_status_of_queue(queue_name, priority_queue=False, for_search_queue=None):
    _rabbit_publisher._maybe_reconnect()
    queue_args = {"queue": queue_name, "durable": True}
    if priority_queue:
        queue_args['arguments'] = (
            {"x-max-priority":10} if for_search_queue else {"x-max-priority":5}
        )
    queue = _rabbit_publisher._channel.queue_declare(**queue_args, passive=True)
    return {
        "consumer_count": queue.method.consumer_count,
        "message_count": queue.method.message_count
    }


# Convenience method exposed on the singleton (the indeed/keyword_queuer.py
# script calls publisher.get_queue_info(...) on a `RabbitPublisher` instance —
# add it here as a thin alias so that call site no longer raises AttributeError).
def _get_queue_info_self(self, queue_name, priority_queue=False, for_search_queue=None):
    self._maybe_reconnect()
    queue_args = {"queue": queue_name, "durable": True}
    if priority_queue:
        queue_args['arguments'] = (
            {"x-max-priority": 10} if for_search_queue else {"x-max-priority": 5}
        )
    try:
        q = self._channel.queue_declare(**queue_args, passive=True)
        return {
            "consumer_count": q.method.consumer_count,
            "message_count": q.method.message_count,
        }
    except Exception as e:
        log.warning(f"get_queue_info failed for {queue_name}: {e}")
        return None


RabbitPublisher.get_queue_info = _get_queue_info_self

