# Architecture

## Overview

This repository contains a Telegram bot implemented with aiogram 3. It handles client registration and self-service workflows, calls the Auto Artel HTTP API for business data, uses RabbitMQ for notifications and manager replies, and uses Redis for a chat auto-answer marker. There is no local database, ORM, web frontend, or independent business API in this repository; persistence and the authoritative business rules are outside this codebase.

Verified runtime versions are Python 3.12 in the Docker image and aiogram 3.4.1 in `requirements.txt`. See [BACKEND.md](BACKEND.md) for the code conventions and dependencies.

## Components and layout

| Path | Responsibility |
| --- | --- |
| `polling_bot.py` | Polling entry point; registers routers, middleware, startup and shutdown hooks, and starts RabbitMQ consumers. |
| `webhook_bot.py` | Alternative aiohttp/aiogram webhook entry point, listening on port 9000. |
| `bot.py` | Creates the shared `Bot` and `Dispatcher`, defines general/error handlers, and assembles routers. |
| `handlers/` | Telegram handlers and FSM registration/profile/order flows; `admin_consumer.py` also consumes RabbitMQ events. |
| `middlewares/get_client.py` | Looks up the Telegram sender in the Auto Artel API and injects `client` or `server_error` into handler data. |
| `services/` | Auto Artel HTTP API clients, JWT handling, and Redis marker operations. |
| `models/` | Pydantic data-transfer models for clients, vehicles, orders, chats, and notices; these are not ORM entities. |
| `mappers/` | Converts Telegram messages into API chat-message models. |
| `keyboards/`, `states.py` | Reply keyboards and the client profile FSM states. Registration FSM states are defined in their handler modules. |
| `config.py` | Environment-backed settings, derived connection URLs, queue names, and media limits. |
| `tests/` | `unittest` tests for selected utilities and services. |
| `Dockerfile`, `docker-entrypoint.sh` | Container image and default process entry point. |

## Message and data flows

```mermaid
flowchart LR
    TG[Telegram] --> ENTRY[Polling or webhook entry point]
    ENTRY --> DP[aiogram Dispatcher and routers]
    DP --> MW[GetClientMiddleware]
    MW --> API[Auto Artel HTTP API]
    DP --> H[Registration, profile, order, and chat handlers]
    H --> S[Services and Pydantic DTOs]
    S --> API
    H --> REDIS[Redis auto-answer marker]
    MQ[RabbitMQ queues] --> CON[AdminConsumer]
    CON --> TG
    CON --> S
```

For incoming messages, `GetClientMiddleware` calls `ClientsService.get_by_telegram_id`. A successful lookup is made available as `client`; handler routers that require a registered client filter on this value. Lookup failures set `server_error` and are routed to the user-facing error router. Registration handlers collect values through aiogram FSM states, then call a service. Service classes make authenticated HTTP requests and validate selected API responses into Pydantic models.

For outbound manager messages and automatic notices, `AdminConsumer` declares durable `automatic_notifications` and `chat_messages` queues and sends validated payloads to Telegram. Chat messages may then be written back to the API with their Telegram message ID. The Redis marker under `services/cache_service.py` suppresses repeated automatic acknowledgements for a client for two hours.

## API and authentication

`services/clients_service.py`, `vehicle_service.py`, `order_service.py`, and `chat_service.py` call paths relative to `AUTO_ARTEL_API_BASE_URL`. `services/admin_service.py` obtains and refreshes JWTs using the configured Auto Artel API account and attaches a bearer token. This is service-to-service authentication; no local user password/session system is implemented. Telegram identity is matched by Telegram user ID through the API. Authorization rules enforced by the remote API are not visible here and require verification there.

The webhook entry point registers the handler at `/<BOT_TOKEN>` and calls `set_webhook`; it does not configure aiogram's webhook `secret_token` option. TLS termination, source-IP controls, reverse proxy behavior, and webhook access-log redaction are not defined in this repository.

## Configuration and deployment

`config.py` loads settings from environment variables and `.env` using `pydantic-settings`. It requires bot, webhook, API, AMQP, Redis, and media-directory settings. Secret values are typed as `SecretStr`, then exposed by helper properties when building credentials or URLs. The actual `.env` file is intentionally not documented or copied into these documents.

`Dockerfile` builds on `python:3.12-slim`, installs `requirements.txt`, copies the app, creates a non-root `bot` user, and exposes port 9000. `docker-entrypoint.sh` starts `polling_bot.py`, so the default container uses long polling; `webhook_bot.py` is an alternative that is not selected by the entry point. No compose file, orchestrator manifests, CI pipeline, database migration system, or infrastructure definitions are present in the tracked project files. External API, RabbitMQ, and Redis deployment details are unknown.

## Architecture risks and open questions

- The polling and webhook startup/shutdown paths are duplicated, so behavior can drift. The shipped container selects polling even though the image exposes the webhook port.
- RabbitMQ consumer tasks are created with `asyncio.create_task` and are not retained or explicitly cancelled/awaited at shutdown. Consumer failures and graceful-drain behavior need runtime verification.
- Queue message bodies are logged at debug level. The bodies include user/manager message content and identifiers; avoid enabling verbose logs where those records are sensitive.
- `GetClientMiddleware` logs the full client model, which may include names, phone numbers, Telegram IDs, and vehicle details.
- The photo handler starts `bot.download(...)` calls without awaiting them, and `ChatMessageMapper` only maps message text. Photo transfer to the API is therefore not established by this code path.
- `JWTAuthInterceptor` creates aiohttp sessions lazily, while most service instances do not expose a lifecycle that closes them. Session cleanup should be checked under long-running workloads.
- The success path in `_refresh_access_token` in the current checkout assigns `response.json()` without awaiting it; refresh behavior and fallback login should be verified. This finding reflects the checked-out source, including the pre-existing uncommitted edit to `services/admin_service.py`.
- No schema, transaction, retry/idempotency, rate-limit, or availability contract for the remote API is documented here. Verify those with the Auto Artel API owner.

## Security observations

Confirmed from source: credentials are configured rather than hard-coded and the `.env` file is excluded from Git and Docker build context. However, the webhook route embeds the bot token in its path and has no configured webhook secret token; deployment-level protection is unknown. Untrusted Telegram name text is interpolated into an HTML-mode greeting in `bot.py` without HTML escaping. Client records and raw queue payloads can appear in logs as described above. These are implementation risks to review; no production exploitability was established from repository inspection alone.

There is no configured admin ID (`admins` is an empty list in `config.py`), so `notify_admins` has no recipients as checked in. No local admin authorization workflow is evident; manager-facing messages arrive through RabbitMQ and are trusted by the consumer. Verify broker access controls and upstream authorization outside this repository.
