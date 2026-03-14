from pydantic import BaseModel, Field
from typing import List, Optional, Any
from datetime import datetime

# --- User Schemas ---
class UserBase(BaseModel):
    username: str

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    class Config:
        from_attributes = True

# --- Token Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

# --- Message Schemas ---
class MessageBase(BaseModel):
    content: str
    targets: Optional[List[int]] = None

class MessageCreate(MessageBase):
    channel_id: int

class Message(MessageBase):
    id: int
    timestamp: datetime
    owner_id: int
    channel_id: int
    class Config:
        from_attributes = True

# --- Channel Schemas ---
class ChannelBase(BaseModel):
    name: str

class ChannelCreate(ChannelBase):
    pass

class Channel(ChannelBase):
    id: int
    # messages: List[Message] = Field(default_factory=list)
    class Config:
        from_attributes = True

class ChannelWithMessages(Channel):
        messages: List[Message] = Field(default_factory=list)
