
# Redis and Rate Limiting

## 1. What is Redis?

Redis is an in-memory data storage system (RAM) designed for fast data operations.

In JumysTap, Redis is used for:
- Caching data.
- Storing request counters.
- Limiting the number of user requests.
- Temporarily storing data.

Redis helps reduce the load on PostgreSQL and improves application performance.

## 2. Redis Configuration

The Redis connection is configured in:

`settings/base.py`

The project uses Django Redis Cache Backend.

Main configuration parameters:
- Redis address: `127.0.0.1`
- Port: `6379`
- Redis database: `1`
- Default cache timeout: `300` seconds.
- Key prefix: `jumystap`.

Redis runs inside a Docker container.

## 3. Shared Rate Limiter

The shared rate limiting decorator is implemented in:

`settings/rate_limit.py`

It is designed to be reused across all five applications.

Developers do not need to create separate Redis connections or implement their own rate limiting mechanisms.

## 4. Importing the Decorator

To use the decorator in your application, add the following import:

```python
from settings.rate_limit import rate_limit
```

## 5. Applying Rate Limiting to an Endpoint

Example:

```python
@rate_limit(
    limit=100,
    period=3600,
    scope="vacancies-list",
)
def vacancy_list(request):
    ...
```

This example allows 100 requests within 3600 seconds (1 hour).

Parameters:
- `limit` — maximum number of requests.
- `period` — time period in seconds.
- `scope` — unique name for the endpoint.

Each endpoint must have its own unique `scope`.

## 6. Identity Scopes

The decorator supports three identity scopes.

### 6.1. user

Limits requests based on the authenticated user's ID.

```python
@rate_limit(
    limit=30,
    period=60,
    scope="profile-update",
    identity_scope="user",
)
```

Each authenticated user has an independent request counter.

Anonymous users share the same `user:anonymous` identity in this mode.

### 6.2. ip

Limits requests based on the client's IP address.

```python
@rate_limit(
    limit=30,
    period=60,
    scope="public-endpoint",
    identity_scope="ip",
)
```

All requests from the same IP address share one counter, regardless of authentication status.

### 6.3. user_or_ip

Uses the authenticated user's ID or the IP address for anonymous users.

```python
@rate_limit(
    limit=30,
    period=60,
    scope="applications-list",
    identity_scope="user_or_ip",
)
```

This is the default identity scope.

## 7. Per-Second and Per-Minute Limits

You can configure request limits per second and per minute simultaneously.

```python
@rate_limit(
    per_second=5,
    per_minute=100,
    scope="vacancies-list",
)
def vacancy_list(request):
    ...
```

In this example:
- Maximum 5 requests per second.
- Maximum 100 requests per minute.

Both limits are checked independently.

## 8. Response When the Limit Is Exceeded

When a client exceeds the configured request limit, the decorator raises a Django REST Framework `Throttled` exception.

The API returns:

`429 Too Many Requests`

Example response:

```json
{
    "detail": "Too many requests. Try again later."
}
```

The response also includes information about how long the client should wait before retrying.

## 9. Redis Testing

Redis must be running before executing integration tests.

Check the Redis connection with:

```bash
docker exec -it jumystap-redis redis-cli ping
```

Expected result:

```text
PONG
```

Run Redis tests for the Users application:

```bash
python manage.py test apps.users.test_redis
```

Run all Users application tests:

```bash
python manage.py test apps.users
```

## 10. Rules for Developers

1. Use the shared decorator from `settings.rate_limit`.
2. Do not create separate Redis connections for individual applications.
3. Use a unique `scope` for every endpoint.
4. Choose the appropriate identity scope: `user`, `ip`, or `user_or_ip`.
5. Add endpoint-specific tests inside your own application.
6. Do not duplicate the shared rate limiting implementation in other applications.

All five JumysTap applications can use the same Redis infrastructure and shared rate limiting mechanism.
