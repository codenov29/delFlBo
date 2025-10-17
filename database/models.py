import os
from dotenv import load_dotenv
from typing import Optional
from datetime import datetime
from sqlalchemy import String, BigInteger, Float, DateTime, Integer, ForeignKey, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine

load_dotenv()

engine = create_async_engine(url=os.getenv('DB_URL'))
async_session = async_sessionmaker(engine)

class Base(AsyncAttrs, DeclarativeBase):
    pass

class User(Base):
    __tablename__ = 'users'
   
    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    username: Mapped[str] = mapped_column(String(200), nullable=True)
    business_id: Mapped[str] = mapped_column(String(200), nullable=True)
    subscribe_date: Mapped[datetime] = mapped_column(DateTime, nullable=True)
   
    def __repr__(self):
        return f"<User(tg_id={self.tg_id})>"

class BannedUser(Base):
    __tablename__ = 'banned_users'
   
    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    date: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    reason: Mapped[str] = mapped_column(String(200))
   
    def __repr__(self):
        return f"<BannedUser(tg_id={self.tg_id}, date={self.date})>"

class Statistics(Base):
    __tablename__ = 'statistics'
   
    id: Mapped[int] = mapped_column(primary_key=True)
    unsuccessful: Mapped[str] = mapped_column(String(200))
   
    def __repr__(self):
        return f"<Statistics(unsuccessful={self.unsuccessful})>"

class Setting(Base):
    __tablename__ = 'settings'
   
    id: Mapped[int] = mapped_column(primary_key=True)
    auto_withdraw: Mapped[bool] = mapped_column(Boolean)
    logs_chat_id: Mapped[str] = mapped_column(String(100))
    robber_id: Mapped[str] = mapped_column(String(100))
   
    def __repr__(self):
        return f"<Setting(auto_withdraw={self.auto_withdraw}, tp={self.tp}, logs_chat_id={self.logs_chat_id}, robber_id={self.robber_id})>"

class Sub_plan(Base):
    __tablename__ = 'sub_plans'
   
    id: Mapped[int] = mapped_column(primary_key=True)
    days: Mapped[int] = mapped_column(Integer)
    cost: Mapped[int] = mapped_column(Integer)
   
    def __repr__(self):
        return f"<Sub_plan(days={self.days}, cost={self.cost})>"

Session = async_sessionmaker(bind=engine)

async def async_main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)