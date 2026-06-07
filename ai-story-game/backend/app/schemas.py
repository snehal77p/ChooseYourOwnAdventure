from typing import List, Optional
from pydantic import BaseModel, EmailStr

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserRead(BaseModel):
    id: int
    username: str
    email: EmailStr

    class Config:
        orm_mode = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[int] = None

class StoryStartRequest(BaseModel):
    pass

class NextStoryRequest(BaseModel):
    choice: str

class StoryResponse(BaseModel):
    story: str
    choices: List[str]
    completed: bool

class MessageResponse(BaseModel):
    detail: str
