import os
import pika
import logging
import functools
from concurrent.futures import ThreadPoolExecutor, TimeoutError

from jc_scripts.core.debug import debug_event, is_enabled as _debug_enabled, new_run as _new_run


LOG_FORMAT = ('%(levelname) -10s %(asctime)s %(name) -30s %(funcName) '
              '-35s %(lineno) -5d: %(message)s')

LOGGER = logging.getLogger(__name__)

logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)

thread_pool_executor = ThreadPoolExecutor(max_workers=1)

ENVIRONMENT = os.environ.get("ENVIRONMENT", "PRODUCTION")
TESTING_PREFIX = os.environ.get("TESTING_PREFIX", "")


class Consumer(object):
    """
    Params:
    -------
    1. queue_name: string
    2. callable: function to execute for every message
    3. kwargs:
       - RabbitMQ settings
       - local_args: dict of args to pass to callable
    """

    def __init__(self, queue_name, callable, **kwargs):

        self.should_reconnect = False
        self.was_consuming = False

        self._connection = None
        self._channel = None
        self._closing = False
        self._consuming = False
        self._consumer_tag = None

        self._durable = kwargs.get("durable", True)
        self._queue_name = queue_name
        self._callable = callable
        self._heartbeat = kwargs.get("heartbeat", 90)

        default_host = os.environ.get("RABBITMQ_HOST", "localhost")
        default_port = os.environ.get("RABBITMQ_PORT", "5672")

        self._host = kwargs.get("host", default_host)
        self._port = kwargs.get("port", default_port)
        self._prefetch = kwargs.get("prefetch", 1)
        self._is_priority_q = True if "priority" in kwargs else False

        self.callable_args = kwargs.get("local_args", {})
        self._manual_ack_nack = kwargs.get("manual_ack_nack", False)
        self.no_ack_nack = kwargs.get("no_ack_nack", False)

        self._search_priority_queue = kwargs.get("search_priority", False)

        self._virtual_host = (
            f"provakil_test{TESTING_PREFIX}" if ENVIRONMENT == "TEST" else "/"
        )

        # Optional debug run dir (created lazily on first message)
        self._debug_run = _new_run(f"consumer_{queue_name}") if _debug_enabled() else None

    # ---------------------------------------------------------
    # Connection Management
    # ---------------------------------------------------------
    def connect(self):
        """Connect to RabbitMQ."""

        connection_params = {
            "host": self._host,
            "port": self._port,
            "heartbeat": self._heartbeat,
            "connection_attempts": 5,
            "retry_delay": 2
        }

        if ENVIRONMENT == "TEST":
            connection_params["virtual_host"] = self._virtual_host

        LOGGER.info("Connecting to %s", self._host)
        params = pika.ConnectionParameters(**connection_params)

        return pika.SelectConnection(
            parameters=params,
            on_open_callback=self.on_connection_open,
            on_open_error_callback=self.on_connection_open_error,
            on_close_callback=self.on_connection_closed
        )

    def on_connection_open(self, _unused_connection):
        self.open_channel()

    def on_connection_open_error(self, _unused_connection, err):
        LOGGER.error("Connection open failed: %s", err)
        self.reconnect()

    def on_connection_closed(self, _unused_connection, reason):
        self._channel = None
        if self._closing:
            self._connection.ioloop.stop()
        else:
            LOGGER.warning("Connection closed, reconnect necessary: %s", reason)
            self.reconnect()

    def reconnect(self):
        self.should_reconnect = True
        self.stop()

    # ---------------------------------------------------------
    # Channel Setup
    # ---------------------------------------------------------
    def open_channel(self):
        self._connection.channel(on_open_callback=self.on_channel_open)

    def on_channel_open(self, channel):
        self._channel = channel
        self.add_on_channel_close_callback()
        self.setup_queue(self._queue_name)

    def add_on_channel_close_callback(self):
        self._channel.add_on_close_callback(self.on_channel_closed)

    def on_channel_closed(self, channel, reason):
        LOGGER.warning("Channel %i was closed: %s", channel, reason)
        self.close_connection()

    # ---------------------------------------------------------
    # Queue Setup
    # ---------------------------------------------------------
    def setup_queue(self, q_name):
        queue_declare_args = {}

        if self._is_priority_q:
            queue_declare_args["arguments"] = (
                {"x-max-priority":10}
                if self._search_priority_queue
                else {"x-max-priority":5}
            )

        cb = functools.partial(self.on_queue_declareok, userdata=q_name)

        self._channel.queue_declare(
            queue=q_name,
            durable=self._durable,
            callback=cb,
            **queue_declare_args
        )

    def on_queue_declareok(self, method_frame, userdata):
        self.set_qos()

    def set_qos(self):
        self._channel.basic_qos(
            prefetch_count=self._prefetch,
            callback=self.on_basic_qos_ok
        )

    def on_basic_qos_ok(self, _unused_frame):
        self.start_consuming()

    # ---------------------------------------------------------
    # Consuming
    # ---------------------------------------------------------
    def start_consuming(self):
        self.add_on_cancel_callback()
        self._consumer_tag = self._channel.basic_consume(
            self._queue_name, self.on_message
        )
        self.was_consuming = True
        self._consuming = True

    def add_on_cancel_callback(self):
        self._channel.add_on_cancel_callback(self.on_consumer_cancelled)

    def on_consumer_cancelled(self, method_frame):
        LOGGER.info("Consumer cancelled remotely: %r", method_frame)
        if self._channel:
            self._channel.close()

    # ---------------------------------------------------------
    # Message Handler
    # ---------------------------------------------------------
    def on_message(self, _unused_channel, basic_deliver, properties, body):
        LOGGER.info("Received message #%s from %s",
                    basic_deliver.delivery_tag,
                    self._queue_name)
        debug_event(self._debug_run, "msg_received",
                    queue=self._queue_name,
                    delivery_tag=basic_deliver.delivery_tag,
                    body_len=(len(body) if body else 0),
                    correlation_id=getattr(properties, "correlation_id", None),
                    reply_to=getattr(properties, "reply_to", None))

        def no_ack_nack():
            self._callable(body, basic_deliver, self, **self.callable_args)

        def callable_manual_ack_nack():
            output = True

            if properties.correlation_id or properties.reply_to:
                output = self._callable(properties, body, **self.callable_args)
            else:
                try:
                    output = self._callable(body, **self.callable_args)
                except Exception as err:
                    LOGGER.error(
                        f"Error while calling callable function\n{str(err)}",
                        exc_info=err
                    )

            if self._manual_ack_nack and output is False:
                cb = functools.partial(self.nack_message,
                                       basic_deliver.delivery_tag)
            else:
                cb = functools.partial(self.acknowledge_message,
                                       basic_deliver.delivery_tag)

            self._connection.ioloop.add_callback_threadsafe(cb)

        def callable_auto_ack():
            if properties.correlation_id or properties.reply_to:
                self._callable(properties, body, **self.callable_args)
            else:
                self._callable(body, **self.callable_args)

            cb = functools.partial(
                self.acknowledge_message,
                basic_deliver.delivery_tag
            )
            self._connection.ioloop.add_callback_threadsafe(cb)

        # Run callable in thread pool
        if self._manual_ack_nack:
            submitted_thread = thread_pool_executor.submit(callable_manual_ack_nack)
        elif self.no_ack_nack:
            submitted_thread = thread_pool_executor.submit(no_ack_nack)
        else:
            submitted_thread = thread_pool_executor.submit(callable_auto_ack)

        thread_process_timeout = (
            self._heartbeat / 4 if self._heartbeat else 22.5
        )

        process_running = True

        while process_running:
            try:
                submitted_thread.result(thread_process_timeout)
            except TimeoutError:
                self._connection.ioloop.poll()
                self._connection.ioloop.process_timeouts()
                LOGGER.debug("processing heartbeats")
            finally:
                process_running = not submitted_thread.done()

    # ---------------------------------------------------------
    # Ack / Nack
    # ---------------------------------------------------------
    def acknowledge_message(self, delivery_tag):
        def ack_callback():
            # ✅ Check if channel available
            if not self._channel or not self._channel.is_open:
                LOGGER.warning("Channel unavailable, reconnecting...")
                
                try:
                    self.connect()  # ✅ Reconnect!
                    LOGGER.info("Reconnected successfully")
                except Exception as e:
                    LOGGER.error(f"Failed to reconnect: {e}")
                    return
            
            # ✅ Now ACK
            if self._channel and self._channel.is_open:
                self._channel.basic_ack(delivery_tag=delivery_tag)
                LOGGER.info(f"✅ Message {delivery_tag} acknowledged")
                debug_event(self._debug_run, "ack",
                            queue=self._queue_name, delivery_tag=delivery_tag)
        
        self._connection.ioloop.add_callback_threadsafe(ack_callback)


    def nack_message(self, delivery_tag, requeue=True):
        def nack_callback():
            # ✅ Check channel
            if not self._channel or not self._channel.is_open:
                LOGGER.warning("Channel unavailable, reconnecting...")
                
                try:
                    self.connect()  # ✅ Reconnect!
                    LOGGER.info("Reconnected successfully")
                except Exception as e:
                    LOGGER.error(f"Failed to reconnect: {e}")
                    return
            
            # ✅ Now NACK
            if self._channel and self._channel.is_open:
                self._channel.basic_nack(delivery_tag=delivery_tag, requeue=requeue)
                LOGGER.info(f"✅ Message {delivery_tag} nacked (requeue={requeue})")
                debug_event(self._debug_run, "nack",
                            queue=self._queue_name,
                            delivery_tag=delivery_tag, requeue=requeue)
        
        self._connection.ioloop.add_callback_threadsafe(nack_callback)


    # ---------------------------------------------------------
    # Stop / Close
    # ---------------------------------------------------------
    def stop_consuming(self):
        if self._channel:
            cb = functools.partial(self.on_cancelok, userdata=self._consumer_tag)
            self._channel.basic_cancel(self._consumer_tag, cb)

    def on_cancelok(self, _unused_frame, userdata):
        self._consuming = False
        self.close_channel()

    def close_channel(self):
        self._channel.close()

    def run(self):
        self._connection = self.connect()
        self._connection.ioloop.start()

    def stop(self):
        if not self._closing:
            self._closing = True

            if self._consuming:
                self.stop_consuming()
                self._connection.ioloop.start()
            else:
                self._connection.ioloop.stop()

    def close_connection(self):
        self._consuming = False
        if (
            self._connection.is_closing
            or self._connection.is_closed
        ):
            LOGGER.info("Connection is closing or already closed")
        else:
            self._connection.close()
