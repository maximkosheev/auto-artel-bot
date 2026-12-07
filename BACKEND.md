# Backend and development conventions

## Runtime and dependencies

- The Docker image uses Python 3.12 (`Dockerfile`). The host/developer Python version is not separately pinned.
- `requirements.txt` pins aiogram 3.4.1, PyJWT 2.10.1, Pydantic 2.5.3, DeepDiff 6.7.1, aiohttp 3.9.3, aio-pika 9.4.3, and Redis 7.1.0. `pydantic-settings` is unpinned; there is no lock file.
- `setup.cfg` configures unittest discovery from `tests/`. The README shows `python -m unittest discover` and targeted unittest commands.

## Application organization

Telegram entry points live in `polling_bot.py` and `webhook_bot.py`; router and shared bot setup lives in `bot.py`. Feature handlers live under `handlers/`. Business/API calls are grouped into service classes in `services/`. `models/` contains Pydantic DTOs; `mappers/` translates Telegram objects to DTOs. `keyboards/` and `states.py` hold UI markup and some FSM definitions.

Existing conventions are asynchronous handler and HTTP service methods, module-level loggers, aiogram `Router` filters, Pydantic validation at selected API boundaries, and boolean/`None` results for many non-success HTTP statuses. Follow the relevant nearby module when extending a feature, and make error semantics explicit for any new service method.

## Models, validation, and persistence

`Client`, `Vehicle`, `Order`, `OrderItem`, `ChatMessage`, `AutomaticNotice`, and `ChatNotice` are Pydantic models. They represent API/queue payloads, not database tables. There are no ORM models, local database connections, migrations, relationship declarations, or local transaction boundaries in this repository. `Client.vehicle_list` and `Order.order_item_list` represent nested API data. `services/clients_service.py` uses strict validation for client details; `services/order_service.py` validates each order.

No separate serializer layer exists. Handlers collect and validate a few inputs directly (for example, phone format in `register_client.py` and year format/range in `register_vehicle.py`); the remote API remains responsible for additional business validation. The order and chat service payloads are assembled in their service methods.

## HTTP services and authentication

`services/admin_service.py` implements `JWTAuthInterceptor`: it logs in to `/token/`, refreshes `/token/refresh/`, injects a bearer token, expands path placeholders, filters `None` query parameters, and retries once after HTTP 401. Feature services use it for the client, vehicle, order, and chat endpoints. `chat_service.py` reuses a module-level interceptor; other services construct an interceptor in `__init__`.

Current behavior to account for during changes:

- Most service methods check specific HTTP statuses and return `True`/`False` or a model/`None`; only selected failures raise `AutoArtelHttpException` or `aiohttp.ClientError`.
- Aiohttp responses are returned from the interceptor and handled by feature services. There is no shared typed API error model or documented retry policy beyond 401 token refresh.
- The current `_refresh_access_token` success branch does not await `response.json()`. Confirm and fix with a focused change when authorized; this onboarding task does not change application code.
- `JWTAuthInterceptor` owns a lazy `ClientSession`, but most service call sites do not close it. Define explicit lifecycle ownership before expanding long-lived service use.

## Handlers, authorization, and asynchronous work

`GetClientMiddleware` attaches the API client record to message handler data. Registered-client routers use `MagicData(F.client)`; the general registration flow handles clients without a record. Profile, vehicle, and order forms use aiogram FSM state groups. No explicit FSM storage backend is configured at the dispatcher construction site in `bot.py`; persistence/recovery behavior is not established by project configuration.

No local admin permission system is evident. `config.admins` is an empty list, and API-side authorization rules are outside this repository. Treat message-supplied values as untrusted; validate input at the boundary, escape user-controlled content when using Telegram HTML parse mode, and do not infer authorization from a Telegram message or queue payload alone.

`AdminConsumer` processes two durable RabbitMQ queues. Keep payload schemas in `models/notices.py` synchronized with producers, which are external to this repo. The consumer currently logs raw payload bodies and catches processing errors inside the queue message processing context; verify acknowledgement/retry behavior before changing delivery handling. Startup tasks created by `asyncio.create_task` are not tracked for shutdown.

`CacheService` uses the synchronous `redis.Redis` client and calls `ping()` and Redis operations synchronously. These operations are invoked from an asynchronous handler flow, so latency/blocking should be considered if changing this path.

## Logging and security requirements

- Never log credentials, JWTs, full user/client records, personal data, or raw message bodies. Existing middleware and RabbitMQ debug logging currently include sensitive business/user data; keep this risk in mind and sanitize any changed logging.
- Keep secret values out of Markdown, source, test fixtures, and command output. Add setting names and purpose to documentation only.
- Use HTTPS for external service endpoints in deployed configuration and protect broker/cache credentials at the deployment boundary; actual endpoint schemes and infrastructure controls are not established here.
- `bot.py` interpolates a Telegram-controlled full name into HTML-mode output without escaping. Escape user-controlled strings before HTML-mode responses.
- The webhook path contains the bot token, and no webhook secret token is configured in `webhook_bot.py`. Verify TLS, proxy/access logs, and request authenticity controls in deployment.
- The current photo handling path does not await downloads and the mapper does not include photo data. Validate the complete upload flow before relying on photo size/count checks as an implemented transfer control.

## Tests and change workflow

Tests use the standard library `unittest`, including `IsolatedAsyncioTestCase`, `unittest.mock.patch`, and `AsyncMock` for service calls. Examples are in `tests/services/test_clients_service.py`, `test_order_service.py`, and `test_vehicle_service.py`; utility tests are in `tests/utils_test.py`. Do not use `test.py` as a harmless test: it calls the configured Auto Artel API to register a client. No test suite was run during this documentation-only onboarding.

For new behavior or bug fixes, add/update focused tests in the existing unittest style, mock external APIs/brokers/cache, and preserve the API payload conventions. No formatter, linter, type checker, CI configuration, or coverage requirement is declared in the tracked files. Do not introduce ORM/database migrations unless a new persistence architecture is explicitly designed; there is currently no local database.

See [ARCHITECTURE.md](ARCHITECTURE.md) for component flows, deployment context, and unresolved architectural questions. [AGENTS.md](AGENTS.md) is the concise project instruction entry point.
