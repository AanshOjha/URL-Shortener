import os
from collections import defaultdict

import uvicorn
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from urllib.parse import urlparse

from db import SessionLocal, URL
from utils import encode_base62


load_dotenv()
host = os.environ.get("host")
SHORTCODE_GENERATION_RATE_LIMIT = os.environ.get("SHORTCODE_GENERATION_RATE_LIMIT")
REDIRECT_RATE_LIMIT = os.environ.get("REDIRECT_RATE_LIMIT")

limiter = Limiter(key_func=get_remote_address)
app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# dict as cache 
cache = {}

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


@app.post("/api/v1/shorten")
@limiter.limit(f"{SHORTCODE_GENERATION_RATE_LIMIT}/minute")
def shorten(request: Request, req: ShortenRequest, db: Session = Depends(get_db)):
    if not is_valid_url(req.longUrl):
        return {"error": "Invalid URL"}

    existing_long_url = db.query(URL).filter(URL.long_url == req.longUrl).first()

    if existing_long_url:
        return {"shortUrl": f"http://{host}/{existing_long_url.short_code}"}

    try:
        # 1. Store long URL first
        new_url = URL(long_url=req.longUrl)
        db.add(new_url)
        db.flush()  # Flush to get the ID without committing
        
        # 2. Generate short code from ID
        code = encode_base62(new_url.id)
        
        # 3. Set short code and commit once
        new_url.short_code = code
        db.commit()

        return {"shortUrl": f"http://{host}/{code}"}
    except IntegrityError:
        # Handle race condition: another request created the same URL
        db.rollback()
        existing = db.query(URL).filter(URL.long_url == req.longUrl).first()
        return {"shortUrl": f"http://{host}/{existing.short_code}"}


@app.get("/{code}")
@limiter.limit(f"{REDIRECT_RATE_LIMIT}/minute")
def get_url(request: Request, code: str, db: Session = Depends(get_db)):
    if code in cache:
        click_counter[code] += 1
        return RedirectResponse(cache[code], status_code=302)
    
    url_obj = db.query(URL).filter(URL.short_code==code).first()
    if not url_obj:
        raise HTTPException(status_code=404, detail="Short code not found")
    
    cache[code] = url_obj.long_url
    click_counter[code] += 1
    return RedirectResponse(url_obj.long_url, status_code=302)


# NOTE:
# Click counts are stored in-memory and flushed periodically.
# Some data loss is acceptable for analytics in case of crash.
@app.post("/internal/flush-clicks")
def flush_clicks(db: Session = Depends(get_db)):
    for code, count in click_counter.items():
        db.query(URL).filter(URL.short_code == code).update(
            {"clicks": URL.clicks + count}
        )

    db.commit()
    click_counter.clear()
    return {"status": "flushed"}


if __name__=="__main__":
    uvicorn.run("main:app", port=80, host="0.0.0.0", reload=True)