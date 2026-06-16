#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# JobsConfirmed nightly backup.
#
# Dumps:
#   - Mongo  (via `mongodump` inside the jc-mongo container)
#   - MinIO  (via `mc mirror` from jc-minio)
# Tars everything to /backups/jc-backup-<UTC-timestamp>.tar.gz on the host,
# applies retention, and optionally ships off-box.
#
# Designed to be cron-friendly:
#   0 2 * * * cd /opt/jobsconfirmed/jc_deployment && ./backup/backup.sh >> /var/log/jc-backup.log 2>&1
#
# Env (read from jc_deployment/.env):
#   MONGO_INITDB_ROOT_USERNAME  / MONGO_INITDB_ROOT_PASSWORD
#   MINIO_ACCESS_KEY            / MINIO_SECRET_KEY
#   MINIO_BUCKET_NAME           (defaults to jobsconfirmed)
#   BACKUP_RETENTION_DAYS       (defaults to 14)
#   BACKUP_REMOTE_KIND          one of: s3, rsync, "" (none)
#   BACKUP_REMOTE_TARGET        e.g. s3://my-bucket/jc-backups or user@host:/srv/backups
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

TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
HOST_BACKUP_ROOT="${HOST_BACKUP_ROOT:-/var/backups/jobsconfirmed}"
STAGING_ROOT="${HOST_BACKUP_ROOT}/staging/${TIMESTAMP}"
ARCHIVE_PATH="${HOST_BACKUP_ROOT}/jc-backup-${TIMESTAMP}.tar.gz"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
MINIO_BUCKET="${MINIO_BUCKET_NAME:-jobsconfirmed}"

mkdir -p "${STAGING_ROOT}/mongo" "${STAGING_ROOT}/minio"

# ----- Verify the jc-mongo / jc-minio containers are up -----
require_container() {
    if ! docker inspect -f '{{.State.Running}}' "$1" 2>/dev/null | grep -q true; then
        echo "[backup] ERROR: container $1 is not running." >&2
        exit 1
    fi
}
require_container jc-mongo
require_container jc-minio

# ----- 1) MongoDB dump --------------------------------------------------------
echo "[backup] Dumping MongoDB..."
docker exec jc-mongo mongodump \
    --username "${MONGO_INITDB_ROOT_USERNAME:?MONGO_INITDB_ROOT_USERNAME required}" \
    --password "${MONGO_INITDB_ROOT_PASSWORD:?MONGO_INITDB_ROOT_PASSWORD required}" \
    --authenticationDatabase admin \
    --archive=/tmp/jc-mongo.archive \
    --gzip

docker cp "jc-mongo:/tmp/jc-mongo.archive" "${STAGING_ROOT}/mongo/jc-mongo.archive"
docker exec jc-mongo rm -f /tmp/jc-mongo.archive

# ----- 2) MinIO mirror --------------------------------------------------------
echo "[backup] Mirroring MinIO bucket '${MINIO_BUCKET}'..."
# Use a transient mc container on the jc_net network so we don't need to add
# mc to mongo or minio images.
docker run --rm \
    --network jobsconfirmed_jc_net \
    -e MC_HOST_jc_minio="http://${MINIO_ACCESS_KEY}:${MINIO_SECRET_KEY}@minio:9000" \
    -v "${STAGING_ROOT}/minio:/out" \
    minio/mc:RELEASE.2024-09-16T17-43-14Z \
    mirror --overwrite "jc_minio/${MINIO_BUCKET}" /out

# ----- 3) Tar everything ------------------------------------------------------
echo "[backup] Compressing archive -> ${ARCHIVE_PATH}"
tar -czf "${ARCHIVE_PATH}" -C "${HOST_BACKUP_ROOT}/staging" "${TIMESTAMP}"
rm -rf "${STAGING_ROOT}"

# ----- 4) Retention -----------------------------------------------------------
echo "[backup] Applying retention: ${RETENTION_DAYS} days."
find "${HOST_BACKUP_ROOT}" -maxdepth 1 -name 'jc-backup-*.tar.gz' \
     -type f -mtime "+${RETENTION_DAYS}" -print -delete || true

# ----- 5) Optional off-box upload --------------------------------------------
case "${BACKUP_REMOTE_KIND:-}" in
    "")
        echo "[backup] No BACKUP_REMOTE_KIND set; keeping local copy only."
        ;;
    s3)
        if [ -z "${BACKUP_REMOTE_TARGET:-}" ]; then
            echo "[backup] BACKUP_REMOTE_TARGET unset; skipping s3 upload." >&2
        else
            echo "[backup] Uploading to ${BACKUP_REMOTE_TARGET}..."
            # Requires the host to have `aws` configured (creds via instance role or env).
            aws s3 cp "${ARCHIVE_PATH}" "${BACKUP_REMOTE_TARGET}/$(basename "${ARCHIVE_PATH}")"
        fi
        ;;
    rsync)
        if [ -z "${BACKUP_REMOTE_TARGET:-}" ]; then
            echo "[backup] BACKUP_REMOTE_TARGET unset; skipping rsync upload." >&2
        else
            echo "[backup] rsync to ${BACKUP_REMOTE_TARGET}..."
            rsync -avz --partial "${ARCHIVE_PATH}" "${BACKUP_REMOTE_TARGET}/"
        fi
        ;;
    *)
        echo "[backup] Unknown BACKUP_REMOTE_KIND=${BACKUP_REMOTE_KIND}; skipping." >&2
        ;;
esac

echo "[backup] Done: ${ARCHIVE_PATH}"
