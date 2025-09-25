import os
import copy
import pymongo
from jc_scripts.core.logger import log
from bson import ObjectId
from datetime import datetime
from zoneinfo import ZoneInfo

# ----------------------------
# Internal MongoDB client
# ----------------------------

_main_client = None

def create_mongo_connection(address=None, read_preference=None):
    """
    Create a MongoDB connection.
    'read_preference' should be one of pymongo.ReadPreference attributes.
    """
    global _main_client

    default_address = 'mongodb://localhost:27017'
    if os.environ.get('MONGODB_URI'):
        default_address = os.environ.get('MONGODB_URI')

    auth_kw = {}
    if os.environ.get('MONGODB_USER') and os.environ.get('MONGODB_PW'):
        auth_kw = {
            'username': os.environ.get('MONGODB_USER'),
            'password': os.environ.get('MONGODB_PW'),
            'authSource': 'admin'
        }

    if not read_preference:
        read_preference = pymongo.ReadPreference.PRIMARY_PREFERRED

    client = pymongo.MongoClient(
        address,
        read_preference=read_preference,
        serverSelectionTimeoutMS=3000,
        compressors="zstd",
        **auth_kw
    )

    try:
        client.server_info()
    except pymongo.errors.ServerSelectionTimeoutError:
        log.warning("MongoDB timeout. Retrying without options.")
        client = pymongo.MongoClient(address, **auth_kw)
        try:
            client.server_info()
        except pymongo.errors.ServerSelectionTimeoutError:
            raise Exception(f"MongoDB connection error connecting to {address}")

    _main_client = client
    log.info("Connected to MongoDB")
    return client


def get_jc_collection(db_name, coll_name):
    """
    Get a MongoDB collection.
    Automatically creates the client if needed.
    """
    global _main_client
    if not _main_client:
        _main_client = create_mongo_connection()
    log.info(f"Accessing collection: {db_name}.{coll_name}")
    return _main_client[db_name][coll_name]


# ----------------------------
# Utility Functions
# ----------------------------

def save_document(coll_instance, data):
    """Insert document with createdAt timestamp."""
    data['createdAt'] = datetime.utcnow()
    log.info(f"Inserting into {coll_instance.name}: {data}")
    return coll_instance.insert_one(data).inserted_id


def check_duplicate(coll_instance, query):
    """Check if a document already exists."""
    return coll_instance.count_documents(query) > 0


def is_document_updated(coll_instance, query):
    """Check if there are newer documents after the one found."""
    doc_found = coll_instance.find_one(query)
    if not doc_found:
        return {"savedb": True, "queue": True}

    updated_query = copy.deepcopy(query)
    updated_query.update({'_id': {'$gt': ObjectId(doc_found['_id'])}})
    newer_docs = list(coll_instance.find(updated_query))

    if newer_docs:
        return {"savedb": False, "queue": True}
    return {"savedb": False, "queue": False}


# ----------------------------
# Extended Helper Functions
# ----------------------------

def safe_insert(coll_instance, query, data):
    """Insert only if not already present."""
    if not check_duplicate(coll_instance, query):
        data['createdAt'] = datetime.utcnow()
        log.info(f"Inserting into {coll_instance.name}: {data}")
        return coll_instance.insert_one(data).inserted_id
    return None


def bulk_insert(coll_instance, data_list, ordered=False):
    """Bulk insert multiple documents."""
    if not data_list:
        return []
    return coll_instance.insert_many(data_list, ordered=ordered).inserted_ids


def upsert(coll_instance, query, data):
    """Update if exists, otherwise insert."""
    result = coll_instance.update_one(query, {"$set": data}, upsert=True)
    log.info(f"Upserted {coll_instance} with query {query}: {data}")
    return result.upserted_id or result.modified_count


def find_paginated(coll_instance, query={}, projection=None, page=1, page_size=50, sort=None):
    """Return paginated results."""
    cursor = coll_instance.find(query, projection)
    if sort:
        cursor = cursor.sort(sort)
    return list(cursor.skip((page - 1) * page_size).limit(page_size))


def get_distinct(coll_instance, field, query={}):
    """Return distinct values of a field."""
    return coll_instance.distinct(field, query)


def count_docs(coll_instance, query={}):
    """Count number of documents matching a query."""
    return coll_instance.count_documents(query)


def safe_delete(coll_instance, query, many=True):
    """Delete documents with confirmation."""
    if many:
        return coll_instance.delete_many(query).deleted_count
    return coll_instance.delete_one(query).deleted_count


def ensure_ttl_index(coll_instance, field="createdAt", expire_after_seconds=86400):
    """Ensure TTL index for automatic cleanup."""
    coll_instance.create_index([(field, pymongo.ASCENDING)], expireAfterSeconds=expire_after_seconds)


def mongo_health_check(coll_instance):
    """Check if MongoDB is alive."""
    try:
        coll_instance.database.client.admin.command('ping')
        return True
    except Exception as e:
        log.error(f"MongoDB Health Check Failed: {e}")
        return False
