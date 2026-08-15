import logging
import os
from collections import defaultdict

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv()
from db import SessionLocal, URL
from utils import encode_base62
from redis_client import r

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


host = os.environ.get("HOST")
SHORTCODE_GENERATION_RATE_LIMIT = os.environ.get("SHORTCODE_GENERATION_RATE_LIMIT")
REDIRECT_RATE_LIMIT = os.environ.get("REDIRECT_RATE_LIMIT")

limiter = Limiter(key_func=get_remote_address, storage_uri=os.environ.get("REDIS_URL"))
app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Mount static files
app.mount("/static", StaticFiles(directory="../frontend"), name="static")


click_counter = defaultdict(int)

def is_valid_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def get_db():
    """Dependency for database session management."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class ShortenRequest(BaseModel):
    longUrl: str


class AdminCredentials(BaseModel):
    username: str
    password: str


@app.post("/api/v1/shorten")
@limiter.limit(f"{os.environ.get("SHORTCODE_GENERATION_RATE_LIMIT")}/{os.environ.get("RATE_LIMIT_UNIT")}")
def shorten(request: Request, req: ShortenRequest, db: Session = Depends(get_db)):
    if not is_valid_url(req.longUrl):
        return {"error": "Invalid URL"}

    try:
        # 1. Store long URL first
        new_url = URL(long_url=req.longUrl)
        db.add(new_url)
        db.flush()  # Flush to get the ID without committing
        
        code = encode_base62(new_url.id)
        new_url.short_code = code
        db.commit()

        return {"shortUrl": f"{host}/{code}"}
    
    except IntegrityError:
        # Handle race condition: another request created the same URL
        db.rollback()
        existing = db.query(URL).filter(URL.long_url == req.longUrl).first()
        return {"shortUrl": f"{host}/{existing.short_code}"}


@app.get("/{code}")
@limiter.limit(f"{os.environ.get("REDIRECT_RATE_LIMIT")}/{os.environ.get("RATE_LIMIT_UNIT")}")
def get_url(request: Request, code: str, db: Session = Depends(get_db)):
    cached_url = r.get(f"url:{code}")
    if cached_url:
        logger.info(f"✅ CACHE HIT - {code} -> {cached_url}")
    
        r.incr(f"clicks:{code}")
        return RedirectResponse(cached_url, status_code=302)
    
    url_obj = db.query(URL).filter(URL.short_code==code).first()
    if not url_obj:
        raise HTTPException(status_code=404, detail="Short code not found")
    
    # Store in Redis cache with expiration (e.g., 1 hour = 3600 seconds)
    r.set(f"url:{code}", url_obj.long_url)
    
    r.incr(f"clicks:{code}")
    
    click_counter[code] += 1
    logger.info(f"❌ CACHE MISS - {code} -> {url_obj.long_url} (now cached)")
    
    return RedirectResponse(url_obj.long_url, status_code=302)


@app.post("/internal/flush-clicks")
def flush_clicks(credentials: AdminCredentials):
    if credentials.username != os.environ.get('ADMIN_USER') or credentials.password != os.environ.get('ADMIN_PASS'):
        raise HTTPException(status_code=403, detail="Wrong admin credentials")
    
     
    db = SessionLocal()

    keys = r.keys("clicks:*")

    for key in keys:
        code = key.split(":")[1]    # clicks:abc123 = 57
        count = int(r.get(key))

        db.query(URL).filter(URL.short_code == code).update(
            {"clicks": URL.clicks + count}
        )

        r.delete(key)

    db.commit()
    return {"status": "flushed"}


@app.get("/api/v1/stats/{code}")
async def get_url_stats(code: str):
    db = SessionLocal()
    """Get statistics for a shortened URL"""
    url = db.query(URL).filter(URL.short_code==code).first()
   
    if not url:
        raise HTTPException(status_code=404, detail="URL not found")
    
    # Get click count from Redis (live count)
    redis_clicks = r.get(f"clicks:{code}")
    redis_count = int(redis_clicks) if redis_clicks else 0
    
    # Check if URL is cached
    cached_url = r.get(f"url:{code}")
    is_cached = cached_url is not None
    
    return {
        "shortCode": code,
        "longUrl": url.long_url,
        "clickCount": url.clicks + redis_count,
        "dbClickCount": url.clicks,
        "redisClickCount": redis_count,
        "isCached": is_cached
    }

@app.get("/")
def home():
    return FileResponse("../frontend/index.html")