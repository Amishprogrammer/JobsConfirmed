"""Dedup a RabbitMQ queue by hashing message bodies and re-publishing uniques.

Uses the project singleton `RabbitPublisher` for publish and opens its own
`pika.BlockingConnection` for the drain (we need a synchronous channel so
basic_get works). ACKs are only sent AFTER successful re-publish so a crash
mid-loop leaves messages on the queue for the next drain.
"""

import hashlib
import json
import os

import pika

from jc_scripts.core.linkedin.helpers.queue_helpers import RabbitPublisher

QUEUE_NAME = "companies_queue"

RABBIT_HOST = os.environ.get("RABBITMQ_HOST", "localhost")
RABBIT_PORT = int(os.environ.get("RABBITMQ_PORT", "5672"))


def _open_drain_channel():
    """Open a sync BlockingConnection for basic_get-based draining."""
    params = pika.ConnectionParameters(host=RABBIT_HOST, port=RABBIT_PORT, heartbeat=180)
    conn = pika.BlockingConnection(params)
    ch = conn.channel()
    ch.queue_declare(queue=QUEUE_NAME, durable=True)
    return conn, ch


def get_hash(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def drain_and_requeue_unique():
    publisher = RabbitPublisher()
    conn, channel = _open_drain_channel()
    try:
        unique_messages = {}
        pending_tags = []

        print(f"📥 Draining messages from '{QUEUE_NAME}'...")
        while True:
            method_frame, _props, body = channel.basic_get(queue=QUEUE_NAME, auto_ack=False)
            if not method_frame:
                break
            msg_hash = get_hash(body)
            if msg_hash not in unique_messages:
                unique_messages[msg_hash] = body
            pending_tags.append(method_frame.delivery_tag)

        print(f"✅ {len(unique_messages)} unique messages found.")
        print(f"🔁 Re-queuing back into '{QUEUE_NAME}'...")

        for body in unique_messages.values():
            msg = json.loads(body.decode("utf-8"))
            publisher.queue_message(
                queue_name=QUEUE_NAME, message=msg,
                json_dumps=True, declare_queue=True,
            )

        # Only ACK after successful re-publish — if any publish raises we
        # bail with messages still on the queue and a future drain retries.
        for tag in pending_tags:
            channel.basic_ack(delivery_tag=tag)

        print("🎉 Done! Queue cleaned & deduplicated.\n")
    finally:
        try:
            conn.close()
        except Exception:
            pass


if __name__ == "__main__":
    drain_and_requeue_unique()
