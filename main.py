from fastapi import FastAPI, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
import uvicorn
from db import SessionLocal, URL
from utils import encode_base62
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from collections import defaultdict

limiter = Limiter(key_func=get_remote_address)
app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# host = "localhost"
host = "192.168.1.4"

# dict as cache 
cache = {}

click_counter = defaultdict(int)

class ShortenRequest(BaseModel):
    longUrl: str

@app.post("/api/v1/shorten")
@limiter.limit("5/minute")
def shorten(request: Request, req: ShortenRequest):
    db: Session = SessionLocal()

    existing_long_url = db.query(URL).filter(URL.long_url == req.longUrl).first()

    if existing_long_url:
        return {"shortUrl": f"http://{host}/{existing_long_url.short_code}"}

    # 1. Store long URL first
    new_url = URL(long_url=req.longUrl)
    db.add(new_url)
    db.commit()
    db.refresh(new_url)

    # 2. Generate short code from ID
    code = encode_base62(new_url.id)

    # 3. Save short code
    new_url.short_code = code
    db.commit()

    return {"shortUrl": f"http://{host}/{code}"}

@app.get("/{code}")
@limiter.limit("2/minute")
def get_url(request: Request, code: str):
    db: Session = SessionLocal()

    if code in cache:
        print(cache.values())
        click_counter[code] += 1
        return RedirectResponse(cache[code], status_code=302)
    
    url_obj = db.query(URL).filter(URL.short_code==code).first()
    if not url_obj:
        return {"error": "Short Code not found!"}
    
    cache[code] = url_obj.long_url
    click_counter[code] += 1
    return RedirectResponse(url_obj.long_url, status_code=302)

@app.post("/internal/flush-clicks")
def flush_clicks():
    db: Session = SessionLocal()

    for code, count in click_counter.items():
        db.query(URL).filter(URL.short_code == code).update(
            {"clicks": URL.clicks + count}
        )

    db.commit()
    click_counter.clear()
    return {"status": "flushed"}


if __name__=="__main__":
    uvicorn.run("main:app", port=80, host="0.0.0.0", reload=True)