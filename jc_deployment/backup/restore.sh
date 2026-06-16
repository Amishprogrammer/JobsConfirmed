#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# JobsConfirmed restore.
#
# Usage:
#   ./restore.sh /path/to/jc-backup-20260615T020000Z.tar.gz
#
# What it does:
#   1. Untars the archive to a scratch dir.
#   2. Streams the Mongo archive back into the running jc-mongo container.
#      WARNING: --drop is used; existing collections are replaced.
#   3. Mirrors MinIO contents back into the bucket.
#
# Assumes the docker compose stack is already up (mongo + minio running).
# ---------------------------------------------------------------------------

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"
COMPOSE_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
ENV_FILE="${COMPOSE_DIR}/.env"

if [ -f "${ENV_FILE}" ]; then
    set -a
    # shellcheck disable=SC1090
    . "${ENV_FILE}"
    set +a
fi

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <path-to-jc-backup-archive.tar.gz>" >&2
    exit 1
fi

ARCHIVE="$1"
if [ ! -f "${ARCHIVE}" ]; then
    echo "[restore] archive not found: ${ARCHIVE}" >&2
    exit 1
fi

MINIO_BUCKET="${MINIO_BUCKET_NAME:-jobsconfirmed}"

WORK_DIR="$(mktemp -d)"
trap 'rm -rf "${WORK_DIR}"' EXIT

echo "[restore] Extracting ${ARCHIVE} -> ${WORK_DIR}"
tar -xzf "${ARCHIVE}" -C "${WORK_DIR}"

# Locate the staged folder inside the archive (there's exactly one).
STAGED_DIR="$(find "${WORK_DIR}" -maxdepth 1 -mindepth 1 -type d | head -n1)"
if [ -z "${STAGED_DIR}" ]; then
    echo "[restore] could not find staged dir inside archive" >&2
    exit 1
fi

# ----- 1) Confirm -------------------------------------------------------------
read -r -p "[restore] This will REPLACE all Mongo data and MinIO objects in '${MINIO_BUCKET}'. Continue? [y/N] " ans
case "${ans}" in
    y|Y|yes|YES) : ;;
    *) echo "[restore] aborted."; exit 0 ;;
esac

# ----- 2) MongoDB restore -----------------------------------------------------
if [ -f "${STAGED_DIR}/mongo/jc-mongo.archive" ]; then
    echo "[restore] Restoring MongoDB..."
    docker cp "${STAGED_DIR}/mongo/jc-mongo.archive" jc-mongo:/tmp/jc-mongo.archive
    docker exec jc-mongo mongorestore \
        --username "${MONGO_INITDB_ROOT_USERNAME:?required}" \
        --password "${MONGO_INITDB_ROOT_PASSWORD:?required}" \
        --authenticationDatabase admin \
        --archive=/tmp/jc-mongo.archive \
        --gzip \
        --drop
    docker exec jc-mongo rm -f /tmp/jc-mongo.archive
else
    echo "[restore] No mongo archive found in backup; skipping mongo restore." >&2
fi

# ----- 3) MinIO restore -------------------------------------------------------
if [ -d "${STAGED_DIR}/minio" ]; then
    echo "[restore] Restoring MinIO bucket '${MINIO_BUCKET}'..."
    docker run --rm \
        --network jobsconfirmed_jc_net \
        -e MC_HOST_jc_minio="http://${MINIO_ACCESS_KEY}:${MINIO_SECRET_KEY}@minio:9000" \
        -v "${STAGED_DIR}/minio:/in" \
        minio/mc:RELEASE.2024-09-16T17-43-14Z \
        mirror --overwrite /in "jc_minio/${MINIO_BUCKET}"
else
    echo "[restore] No minio dir found in backup; skipping minio restore." >&2
fi

echo "[restore] Done."
