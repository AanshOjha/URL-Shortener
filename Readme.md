# URL Shortener

A minimal URL shortener built with FastAPI and SQLite. It exposes a simple API to create short codes for long URLs and redirects requests to the original URL. A lightweight static frontend is included for quick usage.

## Tech Stack
- FastAPI (API server)
- SQLAlchemy + SQLite (persistence)
- Vanilla HTML/CSS/JS (static frontend)

## Project Structure
- [main.py](main.py): FastAPI app with shorten and redirect routes
- [db.py](db.py): Database models and session setup
- [utils.py](utils.py): Base62 encoder used to generate short codes
- [requirements.txt](requirements.txt): Python dependencies

## Getting Started (Windows)

### 1) Set up environment
```powershell
python -m venv .venv
. .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2) Run the backend
```powershell
python .\main.py
```
By default the app starts on host `0.0.0.0` and port `80`.

## API

### Create short URL
- Method: POST
- Path: `/api/v1/shorten`
- Body:
```json
{ "longUrl": "https://example.com/some/very/long/path" }
```
- Success Response:
```json
{ "shortUrl": "http://<host>/<code>" }
```
The current implementation returns a URL using the server host configured inside the app (e.g. `http://192.168.1.4/<code>`).

### Redirect by code
- Method: GET
- Path: `/{code}`
- Behavior: Returns `302` redirect to the original long URL.

## How It Works
1. On POST, the long URL is stored in SQLite and an ID is generated.
2. The ID is converted to Base62 using `encode_base62()` in [utils.py](utils.py).
3. The resulting short code is saved and returned as `shortUrl`.
4. On GET `/{code}`, the app looks up the code and issues a redirect.

## Notes
- Duplicate long URLs return the same existing short code.
- The SQLite database file ([urls.db](urls.db)) is created automatically.
- For local-only usage, ensure nothing else is bound to port `80`.

## Future Enhancements
- Switch to PostgreSQL
- Add Redis caching
- Celery for async tasks
- Dockerization and CI/CD

### Rate Limiter (Security)

ByteByteGo wrap-up: malicious users can spam shorten API.
Simple POC limiter:
max 5 requests/minute per IP
Use slowapi library.