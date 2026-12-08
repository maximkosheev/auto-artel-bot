# Project instructions

## Overview

Telegram client bot using aiogram 3, an external Auto Artel HTTP API, RabbitMQ notices/replies, and Redis chat markers. It has no local database or ORM. The Docker image uses Python 3.12; `requirements.txt` pins aiogram 3.4.1. See [ARCHITECTURE.md](ARCHITECTURE.md) and [BACKEND.md](BACKEND.md) for verified details and open questions.

## Project map and terminology

- Entrypoints: `polling_bot.py` (Docker default) and `webhook_bot.py` (aiohttp webhook).
- `handlers/`: Telegram flows; `services/`: API, JWT, and Redis access; `models/`: Pydantic DTOs, not database entities; `middlewares/`: client lookup; `mappers/`: Telegram-to-DTO conversion.
- “Client” is the API client record associated with a Telegram user ID. “Notices” and manager chat replies arrive through the durable RabbitMQ queues `automatic_notifications` and `chat_messages`.

## Engineering priorities

Act as a senior Python/aiogram 3 async developer, an API/integration engineer, and an application security reviewer. Preserve compatibility with current bot flows and API payloads. Treat security and sensitive-data handling as part of every change.

## General rules

- Inspect the relevant implementation and tests before changing code; extend established patterns where they fit.
- Avoid duplicate behavior, unnecessary dependencies, and unnecessary architectural complexity.
- Identify breaking API, queue, or user-flow changes before making them.
- Never commit secrets, credentials, personal data, or production configuration values.
- Do not weaken authentication, authorization, validation, or transport protections to make a flow work.
- Never silently ignore existing test failures. Add/update tests for new behavior and bug fixes, mocking external systems.
- Follow local naming, logging, and formatting conventions; keep logs free of credentials, tokens, personal data, and raw message bodies.
- Keep documentation aligned with material changes to handlers, API contracts, queues, configuration, or deployment.

## aiogram and async rules

- Use aiogram 3 routers, filters, typed handler arguments, and FSM patterns already present in `handlers/`.
- Treat Telegram messages, callback data, and RabbitMQ payloads as untrusted input. Validate payloads and escape user-controlled text rendered with Telegram HTML parse mode.
- Keep blocking I/O off the event loop; account for the synchronous Redis client in `services/cache_service.py`.
- Retain and shut down background tasks cleanly. Preserve queue acknowledgement/retry semantics and test malformed/transient failure handling.
- Ensure aiohttp sessions and other long-lived clients have explicit owners and are closed at shutdown.

## Security and access control

- Preserve secret handling through environment-backed settings; document variable names and purpose, never values.
- Verify authorization at the appropriate trusted boundary. Client lookup by Telegram ID is not a substitute for API-side object authorization; no local admin allowlist is configured in the current checkout.
- Protect webhook authenticity and avoid exposing its token in logs or URLs beyond the required route configuration.
- Do not log full client objects, raw queue payloads, chat contents, authentication headers, or secrets. Review security implications of each meaningful change.

## Tests and operations

- Use the repository's `unittest` conventions (`IsolatedAsyncioTestCase` and `AsyncMock` for async services). Do not call production services from tests.
- `test.py` performs a real client-registration API call; do not run it as a test suite.
- No local database or migration framework exists. If a database/schema change is proposed, first document the new persistence design and migration/rollback plan; do not invent a migration convention.
- Avoid dependency changes without a concrete need. Update `requirements.txt` deliberately and document why a new or changed dependency is needed. There is no lock file.
- Configuration changes must update `config.py` and the documentation of variable names/purpose without exposing secret values. Never inspect or copy `.env` contents into docs.
- Do not run deployment scripts, migrations, or commands that connect to external systems during documentation/review tasks unless explicitly requested.

## Review checklist

Before completing a code change, inspect the diff for compatibility, input validation, API/queue payload shape, async blocking/resource cleanup, log privacy, and authorization. Add or update focused tests and report any existing failures rather than hiding them. Keep [ARCHITECTURE.md](ARCHITECTURE.md) and [BACKEND.md](BACKEND.md) synchronized when implementation details change.

When reporting code review findings, assign each finding a unique identifier (for example, `F-001`, `F-002`) and include it in the finding heading so it can be referenced in follow-up discussion. Keep identifiers unique within that review.
