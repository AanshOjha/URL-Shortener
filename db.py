import os
from sqlalchemy import Integer, String, create_engine, Column
from sqlalchemy.orm import sessionmaker, declarative_base


DATABASE_URL = "sqlite:///./urls.db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()

class URL(Base):
    __tablename__ = "urls"

    id = Column(Integer, primary_key=True, index=True)
    long_url = Column(String, unique=True, index=True)
    short_code = Column(String, index=True)
    clicks = Column(Integer, default=0)

Base.metadata.create_all(bind=engine)