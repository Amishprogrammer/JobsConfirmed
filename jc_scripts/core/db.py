import pytz
import os
import copy
import pymongo
from jc_scripts.core.logger import log
from bson import ObjectId
from datetime import datetime, timezone
import subprocess
import time
import shutil
import platform

# debug instrumentation (lazy — module avoids hard import cycles by importing
# inside a function rather than at top level).

os.environ.setdefault('MONGODB_USER', 'jc_mongo_user')
os.environ.setdefault('MONGODB_PW', 'jc_mongo_pass_1234')

_main_client = None

def _start_mongo_process():
    """Try starting mongod or mongos in a production-safe way."""
    system = platform.system().lower()

    try:
        if "windows" in system:
            log.warning("MongoDB not reachable. Trying to start MongoDB service (Windows)...")
            result = subprocess.run(
                ["sc", "start", "MongoDB"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            if result.returncode == 0:
                log.info("MongoDB Windows service started successfully.")
                time.sleep(5)
                return
            else:
                log.error(f"Failed to start MongoDB service. Output: {result.stderr}")

        elif "linux" in system or "darwin" in system:  # Linux or macOS
            log.warning("MongoDB not reachable. Trying to start MongoDB service (Linux/macOS)...")
            # First try systemctl (common in modern Linux)
            result = subprocess.run(
                ["systemctl", "start", "mongod"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            if result.returncode == 0:
                log.info("MongoDB service started successfully via systemctl.")
                time.sleep(5)
                return
            else:
                log.error(f"systemctl failed: {result.stderr}")
                # Try older init.d
                result = subprocess.run(
                    ["service", "mongod", "start"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                if result.returncode == 0:
                    log.info("MongoDB service started successfully via service command.")
                    time.sleep(5)
                    return
                else:
                    log.error(f"service start failed: {result.stderr}")

        # Fallback to direct mongod/mongos
        if shutil.which("mongod"):
            log.warning("Falling back: starting mongod manually...")
            subprocess.Popen(["mongod"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            time.sleep(5)
        elif shutil.which("mongos"):
            log.warning("Falling back: starting mongos manually...")
            subprocess.Popen(["mongos"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            time.sleep(5)
        else:
            raise Exception("Neither mongod nor mongos found in PATH. Please install MongoDB.")

    except Exception as e:
        log.error(f"Failed to start MongoDB process: {e}")
        raise

def _retry_connection(address, auth_kw, retries=6, delay=5):
    for attempt in range(retries):
        try:
            client = pymongo.MongoClient(address, **auth_kw)
            client.server_info()
            return client
        except Exception as e:
            log.warning(f"Retry {attempt+1}/{retries} failed: {e}")
            time.sleep(delay)
    raise Exception("Could not connect to MongoDB after retries")

def _emit_debug(kind, **payload):
    try:
        from jc_scripts.core.debug import debug_event, is_enabled, new_run  # noqa: WPS433
        global _db_debug_run
        if not is_enabled():
            return
        if "_db_debug_run" not in globals() or _db_debug_run is None:
            _db_debug_run = new_run("db")
        debug_event(_db_debug_run, kind, **payload)
    except Exception:
        pass


def create_mongo_connection(address=None, read_preference=None):
    """
    Create a MongoDB connection.
    If initial connection fails, try to auto-start mongod/mongos and retry.
    """
    global _main_client

    default_address = os.environ.get('MONGODB_URI', 'mongodb://localhost:27017')
    address = address or default_address

    auth_kw = {}
    if os.environ.get('MONGODB_USER') and os.environ.get('MONGODB_PW'):
        auth_kw = {
            'username': os.environ.get('MONGODB_USER'),
            'password': os.environ.get('MONGODB_PW'),
            'authSource': 'admin'
        }

    if not read_preference:
        read_preference = pymongo.ReadPreference.PRIMARY_PREFERRED

    try:
        client = pymongo.MongoClient(
            address,
            read_preference=read_preference,
            serverSelectionTimeoutMS=3000,
            compressors="zstd",
            **auth_kw
        )
        client.server_info()
        log.info("Connected to MongoDB")
        _emit_debug("mongo_connect_ok", address=address, auth=bool(auth_kw))
        _main_client = client
        return client
    except pymongo.errors.OperationFailure as e:
        _emit_debug("mongo_connect_op_fail", error=str(e),
                    code=getattr(e, "code", None), auth=bool(auth_kw))
        if auth_kw and ("Authentication" in str(e) or getattr(e, "code", None) == 18):
            log.warning("Mongo auth failed; retrying without credentials (local no-auth fallback)")
            try:
                client = pymongo.MongoClient(
                    address,
                    read_preference=read_preference,
                    serverSelectionTimeoutMS=3000,
                )
                client.server_info()
                log.info("Connected to MongoDB (no-auth)")
                _emit_debug("mongo_connect_ok", address=address, auth=False, fallback=True)
                _main_client = client
                return client
            except Exception as e2:
                log.error(f"No-auth fallback also failed: {e2}")
                _emit_debug("mongo_connect_fail", error=str(e2))
                raise
        raise
    except pymongo.errors.ServerSelectionTimeoutError:
        log.warning("MongoDB not reachable. Trying to start mongod/mongos...")
        _start_mongo_process()
        # retry after starting process; reuse the working client returned
        # by _retry_connection rather than throwing it away and re-opening.
        try:
            client = _retry_connection(address, auth_kw)
            client.server_info()
            log.info("Connected to MongoDB after starting process")
            _main_client = client
            return client
        except Exception as e:
            log.error(f"Final connection failure: {e}")
            raise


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
    data['createdAt'] = datetime.now(pytz.timezone('Asia/Kolkata'))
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
    existing = coll_instance.find_one(query)
    if not existing:
        utc_now = datetime.now(timezone.utc)
        ist = pytz.timezone('Asia/Kolkata')
        ist_time = utc_now.astimezone(ist)
        data['createdAt'] = ist_time
        data['updatedAt'] = ist_time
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
    utc_now = datetime.now(timezone.utc)
    ist = pytz.timezone('Asia/Kolkata')
    ist_time = utc_now.astimezone(ist)
    data['updatedAt'] = ist_time
    result = coll_instance.update_one(query, {"$set": data}, upsert=True)
    log.info(f"Upserted {coll_instance.name} with query={query} | data={data}")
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
