from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from . import models, schemas, auth

# --- User CRUD ---
async def get_user_by_username(db: AsyncSession, username: str):
    result = await db.execute(select(models.User).filter(models.User.username == username))
    return result.scalars().first()

async def create_user(db: AsyncSession, user: schemas.UserCreate):
    hashed_password = auth.get_password_hash(user.password)
    db_user = models.User(username=user.username, hashed_password=hashed_password)
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user

# --- Channel CRUD ---
async def get_channel(db: AsyncSession, channel_id: int):
    result = await db.execute(select(models.Channel).filter(models.Channel.id == channel_id))
    return result.scalars().first()

async def create_channel(db: AsyncSession, channel: schemas.ChannelCreate):
    db_channel = models.Channel(name=channel.name)
    db.add(db_channel)
    await db.commit()
    await db.refresh(db_channel)
    return db_channel

# --- Message CRUD ---
async def create_message(db: AsyncSession, message: schemas.MessageCreate, user_id: int):
    db_message = models.Message(
        content=message.content,
        owner_id=user_id,
        channel_id=message.channel_id,
        targets=message.targets
    )
    db.add(db_message)
    await db.commit()
    await db.refresh(db_message)
    return db_message

async def get_messages_by_channel(db: AsyncSession, channel_id: int, limit: int = 50):
    result = await db.execute(
        select(models.Message)
        .filter(models.Message.channel_id == channel_id)
        .order_by(models.Message.timestamp.desc())
        .limit(limit)
    )
    return result.scalars().all()
