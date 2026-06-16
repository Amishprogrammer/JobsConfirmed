# JobsConfirmed On-Prem Deployment Guide

This guide walks a college IT team through deploying JobsConfirmed on a single Linux server, end to end. Everything below assumes the server is a fresh installation reachable on a private network or with public DNS.

---

## 1. Prerequisites

### Hardware baseline (recommended)
| Component | Minimum | Recommended |
| --- | --- | --- |
| vCPU | 4 | 8 |
| RAM | 16 GB | 32 GB |
| SSD | 200 GB | 500 GB |
| OS | Ubuntu 22.04 LTS / Debian 12 / RHEL 9 | Ubuntu 22.04 LTS |

The Python scraper container is the heaviest single piece (~1.5 GB image, Chromium pulls ~300 MB at runtime). If you plan to run many scrapers concurrently, scale CPU and RAM accordingly.

### Network & DNS
- Reserve an FQDN for the deployment (e.g. `jobsconfirmed.your-college.edu`).
- Point an A / AAAA record at the server. If you can't yet, you can keep using a self-signed cert and a `/etc/hosts` entry on operator machines during early testing.
- Open inbound `tcp/80` and `tcp/443` only. Everything else stays internal.

### Software
- Docker Engine 24+ and the Docker Compose v2 plugin. The default Ubuntu / RHEL repos ship recent enough versions:
  ```bash
  curl -fsSL https://get.docker.com | sudo bash
  sudo usermod -aG docker "$USER"   # log out / back in
  docker compose version            # should print v2.x
  ```
- `git` (to clone the repo).
- `openssl` (only used inside containers, but handy for ad-hoc checks).

---

## 2. Get the code

```bash
sudo mkdir -p /opt/jobsconfirmed && sudo chown "$USER":"$USER" /opt/jobsconfirmed
cd /opt/jobsconfirmed
git clone https://github.com/<your-org>/jobsconfirmed.git .
cd jc_deployment
```

> If you received a tarball instead of git access, extract it into `/opt/jobsconfirmed` so the directory layout matches.

---

## 3. Configure environment

```bash
cp .env.example .env
$EDITOR .env
```

Fill in every `CHANGE_ME_*` value. The compose file uses `${VAR:?...}` syntax for required vars, so a forgotten value will produce a clear error on `docker compose up` instead of a confusing runtime failure.

Pay special attention to:
- `DOMAIN` — must match the FQDN you reserved; it goes into both the nginx server_name and the self-signed cert's SAN.
- `MONGO_URI` — the host portion must be `mongo` (the compose service name).
- `VITE_BACKEND_URI` — this is baked into the frontend bundle at build time. To change it later, rebuild `web-app`.

---

## 4. First boot

The stack has a few one-shot initializers. They are idempotent and ship as compose services that exit cleanly when there is nothing to do.

```bash
# Build all images (web-backend, web-app, python-worker, mongo).
docker compose build

# Start everything. init-tls + init-minio-bucket run once and exit;
# the long-lived services (mongo, redis, rabbitmq, minio, web-backend,
# web-app, python-worker, nginx) stay up.
docker compose up -d

# Seed the Permission catalog (one-time on a fresh install).
docker compose --profile seed run --rm seed-permissions
```

Verify with:
```bash
docker compose ps          # all services should be "running" or "exited (0)"
curl -k https://localhost/health   # should print "Services are up and running!"
```

If your DNS already points at the server, hit `https://${DOMAIN}/` from a browser. You will get a cert warning until you swap in a real cert (see §6).

---

## 5. Boot order at a glance

```
init-tls ────► nginx
mongo (healthy) ──► web-backend ──► web-app ──► nginx
redis (healthy) ─┘                         │
minio (healthy) ─┘   init-minio-bucket ────┘
rabbitmq (healthy) ─┘
```

`depends_on: condition: service_healthy` enforces this without any sleep hacks. If web-backend keeps restarting, run `docker compose logs web-backend` — the most common cause is a wrong `MONGO_URI` or unreachable Mongo because the password didn't match the root password baked into `jc-mongo-data` on a previous run (delete the volume to redo init: `docker compose down && docker volume rm jobsconfirmed_jc-mongo-data` — **destroys data**).

---

## 6. Replacing the self-signed cert with Let's Encrypt

The bundled `init-tls` service writes a self-signed cert to the `jc-nginx-certs` volume. For real production you have two easy paths:

### Option A: certbot --webroot (recommended)
1. Add a `certbot` service to your compose override:
   ```yaml
   services:
     certbot:
       image: certbot/certbot:v2.11.0
       container_name: jc-certbot
       volumes:
         - jc-nginx-certs:/etc/letsencrypt
         - jc-certbot-webroot:/var/www/certbot
       entrypoint: /bin/sh -c
       command:
         - >
           certbot certonly --webroot
           --webroot-path /var/www/certbot
           -d ${DOMAIN}
           --email ops@your-college.edu
           --agree-tos --no-eff-email --non-interactive
   volumes:
     jc-certbot-webroot: {}
   ```
2. Mount `jc-certbot-webroot` into nginx at `/var/www/certbot` (the path our nginx.conf already serves under `/.well-known/acme-challenge/`).
3. Update the cert paths in `init/nginx.conf` to `/etc/nginx/certs/live/${DOMAIN}/fullchain.pem` and `…/privkey.pem`.
4. Schedule a renewal: `certbot renew && docker compose exec nginx nginx -s reload` from a cron job.

### Option B: bring-your-own cert
Drop `fullchain.pem` and `privkey.pem` into the `jc-nginx-certs` volume:
```bash
docker run --rm -v jobsconfirmed_jc-nginx-certs:/certs alpine \
  sh -c "rm -f /certs/*"

docker run --rm -v jobsconfirmed_jc-nginx-certs:/certs -v /etc/ssl/jc:/host:ro alpine \
  sh -c "cp /host/fullchain.pem /certs/ && cp /host/privkey.pem /certs/"

docker compose restart nginx
```

Either way, the `init-tls` service will see an existing cert on next boot and leave it alone.

---

## 7. Day-2 operations

### Logs
```bash
docker compose logs -f               # all services
docker compose logs -f web-backend   # one service
docker compose logs --since 1h nginx
```
For long-term retention forward Docker's JSON logs to journald / Loki / your existing log stack via `/etc/docker/daemon.json` log-driver settings.

### Running a scraper / one-off Python job
The `python-worker` container sits idle. Drive it like this:
```bash
docker compose run --rm python-worker \
    python -m jc_scripts.core.linkedin.jobs.job_scanner

docker compose run --rm python-worker \
    python -m jc_scripts.core.linkedin.peoples.referral_messenger --college <id>
```
Cookies persist in the `jc-worker-cookies` volume across runs.

### Backups
A ready-to-use script lives at `backup/backup.sh`. Wire it to cron:
```cron
0 2 * * *  cd /opt/jobsconfirmed/jc_deployment && ./backup/backup.sh >> /var/log/jc-backup.log 2>&1
```
It dumps Mongo, mirrors the MinIO bucket, tars the result into `/var/backups/jobsconfirmed/jc-backup-<UTC>.tar.gz`, applies the retention configured by `BACKUP_RETENTION_DAYS` (14 by default), and optionally ships the archive off-box (`BACKUP_REMOTE_KIND=s3|rsync`, `BACKUP_REMOTE_TARGET=…`).

### Restore
```bash
./backup/restore.sh /var/backups/jobsconfirmed/jc-backup-20260615T020000Z.tar.gz
```
The script will prompt before overwriting Mongo / MinIO contents.

### Updating to a new release
```bash
cd /opt/jobsconfirmed
git fetch && git checkout v1.2.3              # or whichever tag
cd jc_deployment
docker compose build                          # rebuilds with new BUILD_VERSION
docker compose up -d                          # rolling restart of changed containers
docker image prune -f                         # reclaim old layers
```
For a bigger upgrade (Mongo major bump etc.) **always run `backup.sh` first**.

### Rotating secrets
- **Mongo root password**: the root user / password is materialized inside `jc-mongo-data` on first boot. To rotate it, exec into mongo as root and run `db.changeUserPassword(...)`, then update `.env` + restart web-backend / python-worker.
- **JWT_SECRET**: change in `.env`, then `docker compose up -d web-backend`. All existing JWTs invalidate.
- **MinIO root**: easiest is to add a new MinIO user via the console, point the app at the new creds, and disable the old one.

### Operator UIs
With the default nginx config:
- `https://${DOMAIN}/` — the app
- `https://${DOMAIN}/minio-console/` — MinIO console (gate with basic auth before exposing publicly; see comments in `init/nginx.conf`)
- `https://${DOMAIN}/rabbitmq/` — RabbitMQ management UI (same gating)

If you'd rather not expose those at all, restrict by source IP at the firewall or comment out the location blocks.

---

## 8. Local laptop / dev mode

To run the stack on a developer machine with the data-store ports forwarded to the host (so you can connect with Mongo Compass etc.):
```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
```
The dev override binds to `127.0.0.1` only.

---

## 9. Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `docker compose up` exits with "MONGO_URI required" | `.env` not filled | `cp .env.example .env && $EDITOR .env` |
| `web-backend` keeps restarting; logs show "MongoServerError: Authentication failed" | `.env` Mongo password doesn't match what was baked into `jc-mongo-data` on first run | Either fix `.env` to match, or wipe the volume and re-init: `docker compose down && docker volume rm jobsconfirmed_jc-mongo-data && docker compose up -d` (destroys data) |
| Frontend hits the wrong backend URL | `VITE_BACKEND_URI` is a build-arg, not a runtime env | `docker compose build web-app && docker compose up -d web-app` |
| Browser shows blank report PDF | wkhtmltopdf is missing X fonts | confirmed-good in `Dockerfile.jc-python-worker` (we install `xfonts-base` + `xfonts-75dpi`); rebuild the worker image |
| Selenium can't find Chrome | `JC_CHROME_BINARY` not pointing at the in-container binary | already exported in Dockerfile (`/usr/bin/chromium`); ensure you're using the in-container venv (`docker compose run python-worker …`) and not the host venv |
| Nginx 502 on `/api/*` | `web-backend` not healthy yet | wait or `docker compose logs web-backend` |
| init-minio-bucket: "Access Key Id you provided does not exist" | `.env` was changed after MinIO initialized, but the volume still holds the old root creds | wipe `jc-minio-data` (destroys uploaded objects) OR add the new key via the console |
| `seed-permissions` skipped silently | The `permissions` collection already has rows; seeder is conservative-by-design | If you really need to re-seed, drop the collection first |

For anything else, attach `docker compose logs --no-color > /tmp/jc-logs.txt` to your support ticket.

---

## 10. Security checklist (do these before going live)

- [ ] `.env` is `chmod 600` and owned by the deploy user.
- [ ] Replaced the self-signed cert with a real one (Let's Encrypt or college CA).
- [ ] Restricted `/minio-console/` and `/rabbitmq/` (basic-auth, IP allowlist, or removed from the public proxy).
- [ ] Cron job for `backup.sh` is in place and you've verified a restore.
- [ ] Server's firewall blocks everything except 22 (SSH, ideally key-only) and 80/443.
- [ ] `docker logs --since 24h` is being forwarded to your central logging.
- [ ] Mongo, MinIO, RabbitMQ root credentials are unique to this deployment (don't reuse across colleges).
- [ ] You've recorded the values from `.env` in your secrets manager.
