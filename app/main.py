import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import cache, models, schemas
from .db import Base, engine, get_db

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # при старті створюємо таблиці, якщо їх ще нема
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Posts API", version="2.0.0", lifespan=lifespan)


@app.get("/health")
def health(db: Session = Depends(get_db)):
    # перевіряємо, що база відповідає, а не тільки що процес живий
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


# ---------- автори ----------

@app.post("/authors", response_model=schemas.AuthorOut, status_code=201)
def create_author(data: schemas.AuthorCreate, db: Session = Depends(get_db)):
    author = models.Author(**data.model_dump())
    db.add(author)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Автор з таким email вже існує")
    db.refresh(author)
    return author


@app.get("/authors/{author_id}", response_model=schemas.AuthorOut)
def get_author(author_id: int, db: Session = Depends(get_db)):
    author = db.get(models.Author, author_id)
    if author is None:
        raise HTTPException(404, "Автора не знайдено")
    return author


# ---------- пости ----------

@app.post("/posts", response_model=schemas.PostOut, status_code=201)
def create_post(data: schemas.PostCreate, db: Session = Depends(get_db)):
    if db.get(models.Author, data.author_id) is None:
        raise HTTPException(404, "Автора не знайдено")
    post = models.Post(**data.model_dump())
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


@app.get("/posts", response_model=list[schemas.PostOut])
def list_posts(limit: int = 20, db: Session = Depends(get_db)):
    key = f"posts:{limit}"

    # 1. дивимось у кеш
    cached = cache.get(key)
    if cached is not None:
        log.info("cache=hit key=%s", key)
        return cached

    # 2. немає або термін сплив - читаємо з бази
    stmt = select(models.Post).order_by(models.Post.id.desc()).limit(limit)
    posts = db.scalars(stmt).all()
    result = [schemas.PostOut.model_validate(p).model_dump(mode="json") for p in posts]

    # 3. кладемо в кеш і повертаємо
    cache.set(key, result)
    log.info("cache=%s key=%s", "miss" if cache.enabled() else "off", key)
    return result


@app.get("/posts/{post_id}", response_model=schemas.PostOut)
def get_post(post_id: int, db: Session = Depends(get_db)):
    post = db.get(models.Post, post_id)
    if post is None:
        raise HTTPException(404, "Пост не знайдено")
    return post