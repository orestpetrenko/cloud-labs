import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# рядок підключення береться зі змінної середовища, а не з коду,
# щоб пароль від бази не потрапив у репозиторій
DATABASE_URL = os.environ["DATABASE_URL"]

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    # на кожен запит відкриваємо сесію і після нього закриваємо
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()