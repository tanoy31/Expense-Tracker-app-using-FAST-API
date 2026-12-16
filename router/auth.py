from fastapi import FastAPI,Depends,HTTPException,APIRouter,Query
from pydantic import BaseModel,Field
from models import User
from fastapi.responses import JSONResponse
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from database import SessionLocal
from typing import Annotated,Optional
from fastapi.security import OAuth2PasswordRequestForm,OAuth2PasswordBearer
from jose import jwt,JWTError
from datetime import timedelta,datetime,timezone

router=APIRouter()

bcrypt_context=CryptContext(schemes=['bcrypt'],deprecated='auto')
OAuth2_brarer=OAuth2PasswordBearer(tokenUrl='auth/login')
SECRET_KEY='0c47b96f8d66d61ac42c7d57388da6f68a6be37444fdfc8f3688e1df17327dbb'
ALGORITHM='HS256'

class CreateUser(BaseModel):
    username:str
    email:str
    password:str

class updateUser(BaseModel):
    username:Optional[str]=Field(default=None)
    email:Optional[str]=Field(default=None)
    password:Optional[str]=Field(default=None)

class Token(BaseModel):
    access_token:str
    token_type:str

def authenticate_user(username,password,db):
    user=db.query(User).filter(User.username==username).first()
    if user is None:
        return False
    if bcrypt_context.verify(password,user.hashed_password):
        return user
    return False

def create_access_token(username:str,user_id:int,expires_delta:timedelta):
    encode={'sub':username,'id':user_id}
    expires=datetime.now(timezone.utc)+expires_delta
    encode.update({'exp':expires})
    return jwt.encode(encode,SECRET_KEY,algorithm=ALGORITHM)

def get_current_user(token:Annotated[str,Depends(OAuth2_brarer)]):
    try:
        payload=jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        username:str=payload.get('sub')
        user_id:int=payload.get('id')

        if username is None or user_id is None:
            raise HTTPException(status_code=404,detail="user not found")
        return {'username':username,'id':user_id}
    
    except JWTError:
        raise HTTPException(status_code=404,detail="user not found")
    
def get_db():
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency=Annotated[Session,Depends(get_db)]
user_dependency=Annotated[dict,Depends(get_current_user)]

@router.post("/auth/register")
def create_user(db:db_dependency,new_user:CreateUser):
    existing_user=db.query(User).filter((User.username==new_user.username) | (User.email==new_user.email)).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username or email already registered")

    user_model=User(
        username=new_user.username,
        email=new_user.email,
        hashed_password=bcrypt_context.hash(new_user.password)
    )
    db.add(user_model)
    db.commit()
    return JSONResponse(status_code=201,content="User created successfully")

@router.post('/auth/login',response_model=Token)
def login(db:db_dependency,form_data:Annotated[OAuth2PasswordRequestForm,Depends()]):
    user=authenticate_user(form_data.username,form_data.password,db)
    if not user:
        raise HTTPException(status_code=401,detail="Incorrect username or password")
    token=create_access_token(user.username,user.id,timedelta(minutes=60))
    return {"access_token": token, "token_type": "bearer"}