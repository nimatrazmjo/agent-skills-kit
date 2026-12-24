from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/orders")


class User(BaseModel):
    id: int


class OrderCreate(BaseModel):
    sku: str


class OrderOut(BaseModel):
    id: int


async def get_session() -> AsyncSession:
    raise NotImplementedError


async def get_current_user() -> User:
    raise NotImplementedError


class _Service:
    async def create_order(self, session: AsyncSession, user: User, body: OrderCreate) -> OrderOut:
        return OrderOut(id=user.id)


service = _Service()
