from fastapi import FastAPI, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import timedelta
from typing import List
import json

from . import models, schemas, crud, auth, database, websocket

app = FastAPI(
    title="Chat AI Project",
    description="Serveur de chat multi-utilisateurs.",
    version="0.1.0",
)

@app.on_event("startup")
async def startup():
    async with database.engine.begin() as conn:
        await conn.run_sync(models.Base.metadata.create_all)

# --- Authentification ---
@app.post("/token", response_model=schemas.Token)
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(), 
    db: AsyncSession = Depends(database.get_db)
):
    user = await crud.get_user_by_username(db, form_data.username)
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/")
async def root():
    return {"message": "Welcome to the Chat server"}

@app.post("/users/", response_model=schemas.User)
async def create_user(user: schemas.UserCreate, db: AsyncSession = Depends(database.get_db)):
    db_user = await crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    return await crud.create_user(db=db, user=user)

@app.post("/channels/", response_model=schemas.Channel)
async def create_channel(channel: schemas.ChannelCreate, db: AsyncSession = Depends(database.get_db)):
    return await crud.create_channel(db=db, channel=channel)

# --- WebSocket Chat ---
@app.websocket("/ws/{channel_id}/{user_id}")
async def websocket_endpoint(
    websocket_conn: WebSocket, 
    channel_id: int, 
    user_id: int,
    db: AsyncSession = Depends(database.get_db)
):
    await websocket.manager.connect(websocket_conn, channel_id, user_id)
    try:
        while True:
            data = await websocket_conn.receive_text()
            message_data = json.loads(data)
            
            # 1. Sauvegarde du message en DB
            msg_create = schemas.MessageCreate(
                content=message_data["content"],
                channel_id=channel_id,
                targets=message_data.get("targets")
            )
            saved_msg = await crud.create_message(db, msg_create, user_id)
            
            # 2. Broadcast du message
            broadcast_payload = {
                "id": saved_msg.id,
                "content": saved_msg.content,
                "owner_id": user_id,
                "channel_id": channel_id,
                "targets": saved_msg.targets,
                "timestamp": str(saved_msg.timestamp)
            }
            await websocket.manager.broadcast(broadcast_payload, channel_id)

    except WebSocketDisconnect:
        websocket.manager.disconnect(websocket_conn, channel_id, user_id)
    except Exception as e:
        print(f"Error: {e}")
        websocket.manager.disconnect(websocket_conn, channel_id, user_id)

@app.get("/api/history/{channel_id}", response_model=List[schemas.Message])
async def get_chat_history(channel_id: int, db: AsyncSession = Depends(database.get_db)):
    return await crud.get_messages_by_channel(db, channel_id)
