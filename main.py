from fastapi import FastAPI,Depends,HTTPException
from sqlalchemy.orm import Session
import models
from database import engine,SessionLocal
from typing import Annotated,Optional,Literal
from models import Transaction,User
from pydantic import BaseModel,Field
from fastapi.responses import JSONResponse
from router import auth
from datetime import date as date_type
from router.auth import get_current_user

app=FastAPI()
models.Base.metadata.create_all(bind=engine)
app.include_router(auth.router)

def get_db():
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()

class create_transaction(BaseModel):
    title:str
    amount:float=Field(gt=0)
    type:Literal["income", "expense"]
    category:str
    date:date_type

class update_transaction(BaseModel):
    title:Optional[str]=Field(default=None)
    amount:Optional[float]=Field(default=None,gt=0)
    type: Optional[Literal["income", "expense"]]=None
    category:Optional[str]=Field(default=None)
    date:Optional[date_type]=Field(default=None)

db_dependency=Annotated[Session,Depends(get_db)]
user_dependency=Annotated[dict,Depends(get_current_user)]

@app.post("/transactions")
def get_data(user:user_dependency,db:db_dependency,new_transaction:create_transaction):
    if user is None:
        raise HTTPException(status_code=401,detail="Failed Authentication")
    
    transaction_model=Transaction(**new_transaction.model_dump(),owner_id=user.get('id'))
    db.add(transaction_model)
    db.commit()
    db.refresh(transaction_model)

    return JSONResponse(status_code=201, content={
        "id": transaction_model.id,
        "title": transaction_model.title,
        "amount": transaction_model.amount,
        "type": transaction_model.type,
        "category": transaction_model.category,
        "date": str(transaction_model.date),
        "owner_id": transaction_model.owner_id,
    })

@app.get("/transactions")
def get_data(user:user_dependency,db:db_dependency):
    if user is None:
        raise HTTPException(status_code=401,detail="Failed Authentication")
    return db.query(Transaction).filter(Transaction.owner_id==user.get('id')).all()

@app.get("/transactions/filter")
def filter_data(user:user_dependency,db:db_dependency,type:Optional[str]=None):
    if user is None:
        raise HTTPException(status_code=401,detail="Failed Authentication")

    query=db.query(Transaction).filter(Transaction.owner_id==user.get('id'))
    if type is not None:
        query=query.filter(Transaction.type==type)
    return query.all()

@app.get("/transactions/{transaction_id}")
def get_single_data(user:user_dependency,db:db_dependency,transaction_id:int):

    if user is None:
        raise HTTPException(status_code=401,detail="Failed Authentication")
    #collecting all using 1st filter,then select the
    specific_result= db.query(Transaction).filter(Transaction.owner_id==user.get('id')).filter(Transaction.id==transaction_id).first()

    if(specific_result is not None):
        return specific_result
    else:
        raise HTTPException(status_code=404,detail="Id not found in database")

@app.put("/transactions/{transaction_id}")
def update_data(user:user_dependency,db:db_dependency,transaction_id:int,update_transaction:update_transaction):

    if user is None:
        raise HTTPException(status_code=401,detail="Failed Authentication")
    
    transaction= db.query(Transaction).filter(Transaction.owner_id==user.get('id')).filter(Transaction.id==transaction_id).first()
    
    if transaction is None:
        raise HTTPException(status_code=404,detail="Id not found in database")
    update_data=update_transaction.model_dump(exclude_unset=True)

    for key,value in update_data.items():
        setattr(transaction,key,value)
    db.commit()
    db.refresh(transaction)
    return JSONResponse(status_code=201, content={
            "id": transaction.id,
            "title": transaction.title,
            "amount": transaction.amount,
            "type": transaction.type,
            "category": transaction.category,
            "date": str(transaction.date),
            "owner_id": transaction.owner_id,
        })

@app.delete('/transactions/{transaction_id}')
def delete(user:user_dependency,db:db_dependency, transaction_id:int):
    if user is None:
        raise HTTPException(status_code=401,detail="Failed Authentication")
    
    transaction= db.query(Transaction).filter(Transaction.owner_id==user.get('id')).filter(Transaction.id==transaction_id).first()
    if transaction is None:
        raise HTTPException(status_code=404,detail="Id not found in database")

    db.query(Transaction).filter(Transaction.id==transaction_id).delete()
    db.commit()
    return JSONResponse(status_code=200,content="Transaction deleted successfully")  
