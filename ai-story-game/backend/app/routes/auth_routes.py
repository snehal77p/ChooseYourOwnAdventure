from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from .. import auth
from .. import models
from .. import schemas
from ..utils.security import create_access_token
from ..dependencies import get_db, get_current_user

router = APIRouter()

@router.post("/signup", response_model=schemas.UserRead)
async def signup(form_data: schemas.UserCreate, db: Session = Depends(get_db)):
    existing_email = auth.get_user_by_email(db, form_data.email)
    if existing_email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    existing_username = auth.get_user_by_username(db, form_data.username)
    if existing_username:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already taken")
    user = auth.create_user(db, form_data.username, form_data.email, form_data.password)
    return user

@router.post("/login", response_model=schemas.Token)
async def login(form_data: schemas.UserLogin, db: Session = Depends(get_db)):
    user = auth.authenticate_user(db, form_data.email, form_data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_access_token(subject=user.id)
    return {"access_token": token, "token_type": "bearer"}

@router.get("/me", response_model=schemas.UserRead)
async def read_current_user(current_user: models.User = Depends(get_current_user)):
    return current_user
