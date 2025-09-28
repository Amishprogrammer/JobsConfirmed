from jc_scripts.core.db import get_jc_collection, safe_insert
from jc_scripts.core.logger import log
ranges = [
    {"_id": "68d6c94864123f2bc8943010", "label": "1 - 5000", "value": 0, "createdAt": "2025-09-25T17:42:34.557Z", "updatedAt": "2025-09-25T17:42:34.557Z"},
    {"_id": "68d6c94864123f2bc8943011", "label": "5001 - 10000", "value": 1, "createdAt": "2025-09-25T17:42:34.557Z", "updatedAt": "2025-09-25T17:42:34.557Z"},
    {"_id": "68d6c94864123f2bc8943012", "label": "10001 - 15000", "value": 2, "createdAt": "2025-09-25T17:42:34.557Z", "updatedAt": "2025-09-25T17:42:34.557Z"},
    {"_id": "68d6c94864123f2bc8943013", "label": "15001 - 20000", "value": 3, "createdAt": "2025-09-25T17:42:34.557Z", "updatedAt": "2025-09-25T17:42:34.557Z"},
    {"_id": "68d6c94864123f2bc8943014", "label": "20001 - 25000", "value": 4, "createdAt": "2025-09-25T17:42:34.557Z", "updatedAt": "2025-09-25T17:42:34.557Z"},
    {"_id": "68d6c94864123f2bc8943015", "label": "25001 - 30000", "value": 5, "createdAt": "2025-09-25T17:42:34.557Z", "updatedAt": "2025-09-25T17:42:34.557Z"},
    {"_id": "68d6c94864123f2bc8943016", "label": "30001 - 35000", "value": 6, "createdAt": "2025-09-25T17:42:34.557Z", "updatedAt": "2025-09-25T17:42:34.557Z"},
    {"_id": "68d6c94864123f2bc8943017", "label": "35001 - 40000", "value": 7, "createdAt": "2025-09-25T17:42:34.557Z", "updatedAt": "2025-09-25T17:42:34.557Z"},
    {"_id": "68d6c94864123f2bc8943018", "label": "40001 - 45000", "value": 8, "createdAt": "2025-09-25T17:42:34.557Z", "updatedAt": "2025-09-25T17:42:34.557Z"},
    {"_id": "68d6c94864123f2bc8943019", "label": "45001 - 50000", "value": 9, "createdAt": "2025-09-25T17:42:34.557Z", "updatedAt": "2025-09-25T17:42:34.557Z"},
    {"_id": "68d6c94864123f2bc894301a", "label": "50001+", "value": 10, "createdAt": "2025-09-25T17:42:34.557Z", "updatedAt": "2025-09-25T17:42:34.557Z"}
]


student_ranges_col = get_jc_collection("jobsconfirmed", "student_ranges")


for r in ranges:
    doc = {k: v for k, v in r.items() if k not in ["_id", "createdAt", "updatedAt"]}
    safe_insert(student_ranges_col, {"label": doc["label"]}, doc)

log.info("Data inserted successfully!")