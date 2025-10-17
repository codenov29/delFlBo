from database.models import async_session, engine
import database.models as md
from sqlalchemy import select, update, func, exists, delete, and_

async def set_user(tg_id, username):
    async with async_session() as session:
        user = await session.scalar(select(md.User).where(md.User.tg_id == tg_id))
        
        if not user:
            session.add(md.User(tg_id=tg_id, business_id=None, subscribe_date=None, username=username))
            await session.commit()
            
        return await session.scalars(select(md.User).where(md.User.tg_id==tg_id))

async def create_plan(days, cost):
    async with async_session() as session:
        session.add(md.Sub_plan(days=days, cost=cost))
        await session.commit()


async def get_users():
    async with async_session() as session:
        return await session.scalars(select(md.User))
    
async def get_user(tg_id):
    async with async_session() as session:
        return await session.scalars(select(md.User).where(md.User.tg_id==tg_id))

async def get_user_business_id(business_id):
    async with async_session() as session:
        return await session.scalars(select(md.User).where(md.User.business_id==business_id))

async def get_plans():
    async with async_session() as session:
        return await session.scalars(select(md.Sub_plan))

async def get_plan(plan_id):
    async with async_session() as session:
        return await session.scalars(select(md.Sub_plan).where(md.Sub_plan.id==plan_id))

async def get_settings():
    async with async_session() as session:
        return await session.scalars(select(md.Setting).where(md.Setting.id==1))

async def check_user(tg_id: int) -> bool:
    async with async_session() as session:
        stmt = select(exists().where(md.User.tg_id==tg_id))
        bool = await session.scalar(stmt)
        return bool
    
async def get_ban_user(tg_id):
    async with async_session() as session:
        return await session.scalars(select(md.BannedUser).where(md.BannedUser.tg_id==tg_id))
    
async def get_total_users() -> int:
    async with async_session() as session:
        result = await session.execute(select(func.count()).select_from(md.User))
        return result.scalar()
    
async def get_total_block():
    async with async_session() as session:
        result = await session.scalars(select(md.Statistics))
        return result

async def upd_auto_withdraw(auto_withdraw):
    async with engine.begin() as conn:
        return await conn.execute(update(md.Setting).where(md.Setting.id==1)
                                  .values(auto_withdraw=auto_withdraw))

async def upd_logs_chat_id(logs_chat_id):
    async with engine.begin() as conn:
        return await conn.execute(update(md.Setting).where(md.Setting.id==1)
                                  .values(logs_chat_id=logs_chat_id))

async def upd_robber_id(robber_id):
    async with engine.begin() as conn:
        return await conn.execute(update(md.Setting).where(md.Setting.id==1)
                                  .values(robber_id=robber_id))

async def upd_statistics(count):
    async with engine.begin() as conn:
        return await conn.execute(update(md.Statistics).where(md.Statistics.id==1)
                                  .values(unsuccessful=count))
        
async def upd_sub_date(tg_id, sub_date):
    async with engine.begin() as conn:
        return await conn.execute(update(md.User).where(md.User.tg_id==tg_id)
                                  .values(subscribe_date=sub_date))

async def upd_sub_date_username(username, sub_date):
    async with engine.begin() as conn:
        return await conn.execute(update(md.User).where(md.User.username==username)
                                  .values(subscribe_date=sub_date))
 
async def upd_business_id(tg_id, business_id):
    async with engine.begin() as conn:
        return await conn.execute(update(md.User).where(md.User.tg_id==tg_id)
                                  .values(business_id=business_id))
        
async def delete_plan(plan_id):
    async with engine.begin() as conn:
        return await conn.execute(delete(md.Sub_plan).where(md.Sub_plan.id==plan_id))