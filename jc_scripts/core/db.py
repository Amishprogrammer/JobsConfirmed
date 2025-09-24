import os
import copy
import pymongo
from jc_scripts.core.logger import log
import warnings
from bson import ObjectId
from datetime import datetime
from zoneinfo import ZoneInfo

# ----------------------------
# Config
# ----------------------------

JC_DB_NAME_TO_ENV_PREFIX = {
    'blobs': 'PUB'
}

init_clients = {
    'PUB': None,
    'MAIN': None
}


# ----------------------------
# Mongo Client Helpers
# ----------------------------

def create_mongo_connection(db_name='', address=None, read_preference=None):
    """
    Helper function to setup a MongoDB connection to a MongoDB instance.
    Any 'address' passed is ignored (kept for backward compatibility).
    'read_preference' should be one of the attributes in pymongo.ReadPreference.
    """
    db_name = db_name.lower()
    if db_name not in JC_DB_NAME_TO_ENV_PREFIX:
        env_prefix = ''
    else:
        env_prefix = JC_DB_NAME_TO_ENV_PREFIX[db_name] + '_'

    default_address = 'mongodb://localhost:27017'
    if os.environ.get('MONGODB_URI'):
        default_address = os.environ.get('MONGODB_URI')

    address = os.environ.get(f'MONGODB_{env_prefix}URI', default_address)
    rs = os.environ.get(f'MONGODB_{env_prefix}RS', 'rs0')

    kw = {}
    if os.environ.get(f'MONGODB_{env_prefix}USER') and os.environ.get(f'MONGODB_{env_prefix}PW'):
        kw = {
            'username': os.environ.get(f'MONGODB_{env_prefix}USER'),
            'password': os.environ.get(f'MONGODB_{env_prefix}PW'),
            'authSource': 'admin'
        }

    if not read_preference:
        read_preference = pymongo.ReadPreference.PRIMARY_PREFERRED

    client = pymongo.MongoClient(
        address,
        replicaSet=rs,
        read_preference=read_preference,
        serverSelectionTimeoutMS=3000,  # safer default than 2ms
        compressors="zstd",
        **kw
    )
    try:
        client.server_info()
    except pymongo.errors.ServerSelectionTimeoutError:
        log.warning(f"MongoDB timeout while connecting to replica set {rs}. Retrying without replicaSet.")
        client = pymongo.MongoClient(address, **kw)
        try:
            client.server_info()
        except pymongo.errors.ServerSelectionTimeoutError:
            raise Exception(f"MongoDB connection error connecting to {address}")

    log.info("Connected to MongoDB")
    return client


def get_collection(mongo_client, db_name, coll_name):
    """
    Deprecated. Use get_pv_collection() instead.
    """
    warnings.warn("Use of get_collection() is deprecated. Please use get_pv_collection() instead.", DeprecationWarning)
    return mongo_client[db_name][coll_name]


def get_jc_collection(db_name, coll_name):
    """
    Return a collection instance for a particular collection of a db.
    """
    if coll_name in JC_DB_NAME_TO_ENV_PREFIX:
        env_prefix = JC_DB_NAME_TO_ENV_PREFIX[coll_name]
        if not init_clients[env_prefix]:
            init_clients[env_prefix] = create_mongo_connection(db_name=coll_name)
        mongo_client = init_clients[env_prefix]
    else:
        if not init_clients['MAIN']:
            init_clients['MAIN'] = create_mongo_connection()
        mongo_client = init_clients['MAIN']

    return mongo_client[db_name][coll_name]


# ----------------------------
# Utility Functions
# ----------------------------

def save_job_to_db(coll_instance, data):
    """Insert job with createdAt timestamp."""
    data['createdAt'] = datetime.utcnow()
    doc = coll_instance.insert_one(data)
    return doc.inserted_id


def check_duplicate(coll_instance, query):
    """Check if a document already exists."""
    return coll_instance.count_documents(query) > 0


def is_profile_updated(coll_instance, query):
    """Check if there are new profile after the given one."""
    profile_found = coll_instance.find_one(query)
    if not profile_found:
        return {"savedb": True, "queue": True}

    updated_find_query = copy.deepcopy(query)
    updated_find_query.update({'_id': {'$gt': ObjectId(profile_found['_id'])}})
    any_new_profile = list(coll_instance.find(updated_find_query))

    if any_new_profile:
        return {"savedb": False, "queue": True}

    return {"savedb": False, "queue": False}


# ----------------------------
# Extended Helper Functions
# ----------------------------

def safe_insert(coll_instance, query, data):
    """Insert only if not already present (based on query)."""
    if coll_instance.count_documents(query) == 0:
        data['createdAt'] = datetime.now(tz=ZoneInfo("Asia/Kolkata"))
        log.info(f"Inserting new document: {data}")
        return coll_instance.insert_one(data).inserted_id
    return None


def bulk_insert(coll_instance, data_list, ordered=False):
    """Bulk insert multiple documents."""
    if not data_list:
        return []
    result = coll_instance.insert_many(data_list, ordered=ordered)
    return result.inserted_ids


def upsert(coll_instance, query, data):
    """Update if exists, otherwise insert."""
    result = coll_instance.update_one(query, {"$set": data}, upsert=True)
    return result.upserted_id or result.modified_count


def find_paginated(coll_instance, query={}, projection=None, page=1, page_size=50, sort=None):
    """Return paginated results from a collection."""
    cursor = coll_instance.find(query, projection)
    if sort:
        cursor = cursor.sort(sort)
    cursor = cursor.skip((page - 1) * page_size).limit(page_size)
    return list(cursor)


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
    """Ensure TTL index for automatic cleanup of old docs."""
    coll_instance.create_index([(field, pymongo.ASCENDING)], expireAfterSeconds=expire_after_seconds)


def mongo_health_check(client):
    """Check if MongoDB is alive."""
    try:
        client.admin.command('ping')
        return True
    except Exception as e:
        log.error(f"MongoDB Health Check Failed: {e}")
        return False
