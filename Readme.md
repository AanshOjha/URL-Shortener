# URL Shortener


[Demo Video](https://github-production-user-asset-6210df.s3.amazonaws.com/108977462/542945027-ae2f0db6-a151-4e54-a7d2-7ed65ef59698.mp4?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Credential=AKIAVCODYLSA53PQK4ZA%2F20260130%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20260130T153942Z&X-Amz-Expires=300&X-Amz-Signature=0107547150bd39036f1448e354a90073618254e945b6926bf31ca6b93e2c0f32&X-Amz-SignedHeaders=host)


High-performance URL shortening service built with FastAPI, PostgreSQL, and Redis.

---

## Features

### Core Functionality
- **URL Shortening** - Convert long URLs to short, shareable links using Base62 encoding
<img width="720" alt="Screenshot (32)" src="https://github.com/user-attachments/assets/9abf06c6-1f0e-47e3-984d-9846e99de5f8" />

- **Fast Redirects using caching**: Redis-cached lookups for instant redirection
<img width="720" alt="image" src="https://github.com/user-attachments/assets/6ca748d2-e069-45e5-aad2-11325c5a3b67" />


- **Click Analytics**: Track click counts per short URL
<img width="720" alt="image" src="https://github.com/user-attachments/assets/2f2d1124-f66f-4acc-b0d0-1208b8ca1a32" />

- **URL Validation**: Ensures only valid HTTP/HTTPS URLs are shortened
<img width="720" alt="Screenshot (42)" src="https://github.com/user-attachments/assets/4c2ab9ea-7570-4824-aeea-4669334db70e" />

- **Duplicate Detection**: Returns existing short code for duplicate URLs
<img width="720" alt="image" src="https://github.com/user-attachments/assets/758330c4-91b2-42b6-ba83-cd9e94a2acba" />

- **Statistics API** - Get detailed stats per URL including cache status and click breakdowns
<img width="1658" height="672" alt="Screenshot 2026-01-29 185753" src="https://github.com/user-attachments/assets/69abc321-52fd-40da-8a27-cc5e52bbd040" />


### Performance & Scalability
- **Redis Caching and logging**: Eliminates database hits for hot URLs. Monitor cache performance with detailed logs.
<img width="720" alt="Screenshot (17)" src="https://github.com/user-attachments/assets/d2aa124d-ab32-4a7b-a6d2-0cf2b8213b42" />

- **Batch Analytics**: Click counts buffered in Redis, flushed periodically to DB
<img width="720" alt="image" src="https://github.com/user-attachments/assets/5ec042e9-6569-4e61-94d3-37122de727b1" />

- **Rate Limiting**: Per-IP limits on shortening and redirects (configurable)
<img width="720" alt="Screenshot (16)" src="https://github.com/user-attachments/assets/b2f2f9a7-c948-4913-bbb1-2231a560fb0c" />

- **Concurrency Safe**: Handles race conditions with IntegrityError handling

---

## 🛠️ Tech Stack

**Backend**
- FastAPI + Uvicorn
- PostgreSQL (persistent storage)
- Redis (caching & rate limiting)
- SlowAPI (rate limiting middleware)

**Frontend**
- HTML5, CSS3, JavaScript
- Modern dark theme with sharp design
- No frameworks, pure vanilla JS

## 📡 API Endpoints

### `POST /api/v1/shorten`
Shorten a URL

**Request:**
```json
{
  "longUrl": "https://example.com/very/long/path"
}
```

**Response:**
```json
{
  "shortUrl": "http://localhost/a1B2c"
}
```

**Rate Limit:** Configurable (default: 10/minute)

---

### `GET /{code}`
Redirect to original URL with click tracking

**Example:** `http://localhost/a1B2c` → redirects to original URL

**Features:**
- Redis cache lookup (fast path)
- Automatic cache population on miss
- Real-time click increment
- Detailed logging (cache hit/miss)

**Rate Limit:** Configurable (default: 20/minute)


## 📊 Monitoring & Logging

The application logs detailed information about:
- **Cache Hits** - `✅ CACHE HIT - {code} -> {url}`
- **Cache Misses** - `❌ CACHE MISS - {code} -> {url} (now cached)`
- **Rate Limiting** - Automatic per-IP throttling
- **Click Tracking** - Real-time analytics with Redis counters

## 🔧 Architecture

**Click Tracking Flow:**
1. User clicks shortened URL → Redis counter increments
2. Clicks accumulate in Redis (fast in-memory operations)
3. Periodic flush moves Redis counts to PostgreSQL (batch write)

### `/api/v1/stats/{code}` 
shows real-time total (DB + Redis)

**Caching Strategy:**
- First redirect → Database lookup, cache in Redis
- Subsequent redirects → Instant Redis cache lookup
- Cache status visible via stats API

**Response:**
```json
{
  "shortCode": "a1B2c",
  "longUrl": "https://example.com/very/long/path",
  "clickCount": 150,
  "dbClickCount": 100,
  "redisClickCount": 50,
  "isCached": true
}
```

**Explanation:**
- `clickCount` - Total clicks (DB + Redis)
- `dbClickCount` - Clicks saved to PostgreSQL
- `redisClickCount` - Pending clicks in Redis (not yet flushed)
- `isCached` - Whether URL is currently cached in Redis

---

### `POST /internal/flush-clicks`
Batch flush click counts from Redis to PostgreSQL (internal endpoint)

**Purpose:** Moves pending click counts from Redis to database for persistence

**Returns:**
```json
{
  "status": "flushed"
}
```

## Redis Architecture

| Feature       | Redis Key Pattern | Purpose                               |
| ------------- | ----------------- | ------------------------------------- |
| Rate Limiting | SlowAPI counters  | Shared limits across workers/restarts |
| Click Counter | `clicks:{code}`   | Atomic increments, batched DB writes  |
| URL Cache     | `url:{code}`      | Fast redirects, reduce DB queries     |

## 🚀 Quick Start

1. Install dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```

2. Set up environment variables (`.env`):
   ```env
   HOST=http://localhost
   REDIS_URL=redis://localhost:6379
   DATABASE_URL=postgresql://user:pass@localhost/urlshortener
   SHORTCODE_GENERATION_RATE_LIMIT=10
   REDIRECT_RATE_LIMIT=20
   RATE_LIMIT_UNIT=minute
   ```

3. Run the server:
   ```bash
   cd backend
   uvicorn main:app --host 0.0.0.0 --port 80
   ```

4. Open `http://localhost` in your browser
