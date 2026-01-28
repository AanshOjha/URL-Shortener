# URL Shortener

High-performance URL shortening service built with FastAPI, PostgreSQL, and Redis.

---

## Features

### Core Functionality
- **URL Shortening**: Convert long URLs to short codes using Base62 encoding
- **Fast Redirects**: Redis-cached lookups for instant redirection
- **Click Analytics**: Track click counts per short URL
- **URL Validation**: Ensures only valid HTTP/HTTPS URLs are shortened
- **Duplicate Detection**: Returns existing short code for duplicate URLs

### Performance & Scalability
- **Redis Caching**: Eliminates database hits for hot URLs
- **Batch Analytics**: Click counts buffered in Redis, flushed periodically to DB
- **Rate Limiting**: Per-IP limits on shortening and redirects (configurable)
- **Concurrency Safe**: Handles race conditions with IntegrityError handling

---

## API Endpoints

### `POST /api/v1/shorten`
Create a short URL.

**Request:**
```json
{
  "longUrl": "https://example.com/very/long/path"
}
```

**Response:**
```json
{
  "shortUrl": "http://192.168.1.4/a1B2c"
}
```

**Rate Limit:** 10 requests/minute (configurable)

---

### `GET /{code}`
Redirect to the original URL.

**Example:** `http://192.168.1.4/a1B2c` → redirects to `https://example.com/...`

**Rate Limit:** 20 requests/minute (configurable)

---

### `POST /internal/flush-clicks`
Batch-write click counts from Redis to PostgreSQL (internal use).

---

## Redis Architecture

| Feature       | Redis Key Pattern | Purpose                               |
| ------------- | ----------------- | ------------------------------------- |
| Rate Limiting | SlowAPI counters  | Shared limits across workers/restarts |
| Click Counter | `clicks:{code}`   | Atomic increments, batched DB writes  |
| URL Cache     | `url:{code}`      | Fast redirects, reduce DB queries     |

**Why Redis?**
- **Caching**: Serve popular URLs from memory (microsecond latency)
- **Click Tracking**: Atomic counters prevent race conditions
- **Rate Limiting**: Distributed rate limits across server instances

---

## Tech Stack

- **Framework**: FastAPI + Uvicorn
- **Database**: PostgreSQL (persistent storage)
- **Cache/Counters**: Redis (high-speed layer)
- **Encoding**: Base62 (ID → short code)
- **Rate Limiting**: SlowAPI + Redis
