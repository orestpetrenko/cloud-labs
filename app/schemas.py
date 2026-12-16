from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AuthorCreate(BaseModel):
    name: str
    email: str


class AuthorOut(AuthorCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class PostCreate(BaseModel):
    title: str
    body: str
    author_id: int


class PostOut(PostCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime