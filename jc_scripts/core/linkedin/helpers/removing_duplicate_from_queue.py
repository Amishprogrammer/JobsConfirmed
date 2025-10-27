import json
import hashlib
from jc_scripts.core.linkedin.helpers.queue_helpers import publish_to_queue, get_connection
import pika

QUEUE_NAME = "companies_queue"

def get_hash(body: bytes) -> str:
    """Generate a hash of the message body to detect duplicates."""
    return hashlib.sha256(body).hexdigest()

def drain_and_requeue_unique():
    connection = get_connection()
    channel = connection.channel()
    channel.queue_declare(queue=QUEUE_NAME, durable=True)

    unique_messages = {}

    print(f"📥 Draining messages from '{QUEUE_NAME}'...")

    while True:
        method_frame, properties, body = channel.basic_get(queue=QUEUE_NAME, auto_ack=False)

        if not method_frame:  # queue empty
            break

        msg_hash = get_hash(body)

        if msg_hash not in unique_messages:
            unique_messages[msg_hash] = body

        # ACK after saving (prevents loss if script dies mid-way)
        channel.basic_ack(delivery_tag=method_frame.delivery_tag)

    print(f"✅ {len(unique_messages)} unique messages found.")
    print(f"🔁 Re-queuing back into '{QUEUE_NAME}'...")

    for body in unique_messages.values():
        msg = json.loads(body.decode("utf-8"))
        publish_to_queue(QUEUE_NAME, msg)

    print("🎉 Done! Queue cleaned & deduplicated.\n")

if __name__ == "__main__":
    drain_and_requeue_unique()
