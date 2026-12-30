# Deploying on AWS

Notes for running this on one server in Mumbai. **Nothing has been deployed, and these steps have
not been run on a server.** The production compose settings were checked on a laptop.

## Architecture

```mermaid
flowchart LR
  U[Customers and staff] -->|HTTPS 443| C
  WA[Vapi, Razorpay, WhatsApp if switched on] -->|HTTPS 443| C
  subgraph EC2[One EC2 server, ap-south-1]
    C[Caddy] -->|127.0.0.1:3000| F[frontend]
    C -->|127.0.0.1:8010| B[backend]
    F --> B
    B --> P[(Postgres)]
    B --> Q[(Qdrant)]
  end
  B --> M[Groq and Gemini]
```

One server is enough to start: the four containers used about 1.8 GB of memory together on a
laptop. It has not been load tested. The API's rate limits are counted in memory, so running more
than one backend would need them moved to a shared store first.

## Server

- Ubuntu 24.04 on `t4g.medium` (2 vCPU, 4 GB, arm64), 40 GB gp3 disk, with 2 GB of swap for builds.
- Security group: inbound 80 and 443 only. Use SSM Session Manager for a shell, so SSH stays shut.
- A fixed public address (Elastic IP) and two DNS names, for example `app.example.com` and
  `api.example.com`.
- Install Docker with the compose plugin (2.24 or newer) and [Caddy](https://caddyserver.com/).

## Secrets and settings

Copy `.env.example` to `.env` on the server, then `chmod 600 .env`. Never commit it. Change:

| Setting | Value |
|---|---|
| `POSTGRES_PASSWORD` | a long random password, set before the first start |
| `GROQ_API_KEY`, `GEMINI_API_KEY` | your keys |
| `PUBLIC_API_URL` | `https://api.example.com` |
| `CORS_ORIGINS` | `https://app.example.com` |

The [pending live tests](PENDING_LIVE_TESTS.md) list the keys each integration needs. If more than
one person manages the server, keep the values in SSM Parameter Store and write `.env` from it.

For Google Calendar, copy the service account key to the server, outside the repository, and put
its full path in `GOOGLE_SERVICE_ACCOUNT_FILE`. The API runs as user 10001, which must be able to
read it: `sudo chown 10001 key.json && sudo chmod 400 key.json`.

## Start

```bash
docker compose --env-file .env -f infra/services.yml -f infra/docker-compose.prod.yml up -d --build
```

`docker-compose.prod.yml` closes the database ports, forces the local fakes off, requires HTTPS
for the sign-in cookie, limits memory and log size, and lets the API read the visitor's address
from Caddy.

Create a business as in the README, with the same two `-f` files and `--env-file`.

## HTTPS

`/etc/caddy/Caddyfile`:

```
app.example.com {
    reverse_proxy 127.0.0.1:3000
}

api.example.com {
    reverse_proxy 127.0.0.1:8010
}
```

Caddy gets and renews the certificates itself. Ports 80 and 443 must be reachable and both names
must point at the server.

## Webhooks

Once HTTPS works, point the outside services at the new address:

- Razorpay: `https://api.example.com/v1/webhooks/razorpay`. Its webhook never arrived through a
  temporary tunnel, so pay a test link and check that it does here. Until then the app asks
  Razorpay about unpaid links by itself (`PAYMENT_CHECK_SECONDS`).
- Vapi: `https://api.example.com/v1/voice/<business slug>`.
- WhatsApp is off (`WHATSAPP_ENABLED=false`) and needs nothing.

## Backups

Postgres holds everything that cannot be rebuilt. Dump it once a day with this line in the
server's crontab (`crontab -e`), after changing the folder. In a crontab `%` must be written `\%`.

```
15 2 * * * cd /srv/ai-support-agent && umask 077 && docker compose --env-file .env -f infra/services.yml -f infra/docker-compose.prod.yml exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > backup-$(date +\%F).dump
```

- Copy the file to a private, encrypted S3 bucket with a rule that deletes copies after 30 days.
  It contains customers' phone numbers.
- Take a daily EBS snapshot with Data Lifecycle Manager. It covers the Qdrant index and `.env`.
- To restore, use `pg_restore` into an empty database. If the index is lost, add the documents again.
- Try a restore before relying on any of this.

## Updates

```bash
git pull && docker compose --env-file .env -f infra/services.yml -f infra/docker-compose.prod.yml up -d --build
```

The backend applies database migrations when it starts. Take a backup first.

## Cost outline

Per month of 730 hours, on demand, in Mumbai, before tax:

| Item | `t4g.medium` | `t4g.large` (8 GB) |
|---|---|---|
| Server ($0.0224 or $0.0448 an hour) | $16.35 | $32.70 |
| 40 GB gp3 disk ($0.0912 per GB) | $3.65 | $3.65 |
| Snapshots, taken as 40 GB ($0.05 per GB) | $2.00 | $2.00 |
| Public IPv4 address ($0.005 an hour) | $3.65 | $3.65 |
| **Total** | **$25.65** | **$42.00** |

Server, disk and snapshot prices are from AWS's price tables dated 2026-12-24; the address price is
from the [VPC pricing page](https://aws.amazon.com/vpc/pricing/). Not included: data transfer out,
S3, the domain name, model usage beyond the free limits, and WhatsApp, voice and payment fees.
