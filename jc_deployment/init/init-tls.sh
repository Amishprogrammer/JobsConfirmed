#!/usr/bin/env sh
# ---------------------------------------------------------------------------
# init-tls.sh — generate a self-signed cert for nginx if one isn't present.
#
# Runs inside the `init-tls` one-shot service. Idempotent: if a cert exists in
# /etc/nginx/certs/fullchain.pem, we leave it alone (so a Let's Encrypt cert
# put there by certbot is preserved).
#
# Env:
#   DOMAIN  - FQDN to embed as CN / SAN (required)
#   DAYS    - cert lifetime in days (default 825 — max accepted by browsers)
# ---------------------------------------------------------------------------

set -eu

CERT_DIR="/etc/nginx/certs"
DAYS="${DAYS:-825}"
DOMAIN="${DOMAIN:-jobsconfirmed.local}"

mkdir -p "${CERT_DIR}"

if [ -s "${CERT_DIR}/fullchain.pem" ] && [ -s "${CERT_DIR}/privkey.pem" ]; then
    echo "[init-tls] Existing cert found at ${CERT_DIR}/fullchain.pem — keeping it."
    exit 0
fi

echo "[init-tls] Generating self-signed cert for CN=${DOMAIN} (valid ${DAYS} days)."

# OpenSSL is preinstalled on alpine. We bake SAN entries for the domain itself
# AND localhost so the cert validates from inside the docker network too.
cat > /tmp/openssl.cnf <<EOF
[req]
distinguished_name = req
prompt = no
default_bits = 2048
default_md = sha256
req_extensions = v3_req

[req_distinguished_name]
C  = US
ST = NA
L  = NA
O  = JobsConfirmed
CN = ${DOMAIN}

[v3_req]
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth, clientAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = ${DOMAIN}
DNS.2 = localhost
IP.1  = 127.0.0.1
EOF

openssl req \
    -x509 \
    -newkey rsa:2048 \
    -nodes \
    -days "${DAYS}" \
    -keyout "${CERT_DIR}/privkey.pem" \
    -out    "${CERT_DIR}/fullchain.pem" \
    -config /tmp/openssl.cnf \
    -extensions v3_req

chmod 600 "${CERT_DIR}/privkey.pem"
chmod 644 "${CERT_DIR}/fullchain.pem"

echo "[init-tls] Done. Cert at ${CERT_DIR}/fullchain.pem"
