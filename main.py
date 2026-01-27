from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
import uvicorn
from db import sessionLocal, URL
from utils import encode_base62

app = FastAPI()

class ShortenRequest(BaseModel):
    longUrl: str

@app.post("/api/v1/shorten")
def shorten(req: ShortenRequest):
    db: Session = sessionLocal()

    existing = db.query(URL).filter(URL.long_url == req.longUrl).first()

    if existing:
        return {"shortUrl": f"http://192.168.1.4/{existing.short_code}"}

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

    return {"shortUrl": f"http://192.168.1.4/{code}"}

@app.get("/{code}")
def get_url(code: str):
    db: Session = sessionLocal()

    url_obj = db.query(URL).filter(URL.short_code==code).first()
    if not url_obj:
        return {"error": "Short Code not found!"}
    
    return RedirectResponse(url_obj.long_url, status_code=302)

if __name__=="__main__":
    uvicorn.run("main:app", port=80, host="0.0.0.0", reload=True)