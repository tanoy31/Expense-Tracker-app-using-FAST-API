from test.test_main import client
from main import app
from fastapi import status
from router.auth import get_current_user
from database import SessionLocal
from models import Transaction, User
from datetime import date

def override_get_current_user():
    return {
        'id':1,
        'username':'testuser'
    }

def fake_data():
    db = SessionLocal()
    db.query(Transaction).filter(Transaction.id==11).delete()
    if db.query(User).filter(User.id == 1).first() is None:
        user = User(
            id=1,
            username='testuser',
            email='testuser@example.com',
            hashed_password='testing'
        )
        db.add(user)
    transaction=Transaction(
        id=11,
        title='testing',
        amount=250,
        type='expense',
        category='Food',
        date=date(2026,12,16),
        owner_id=1
    )
    db.add(transaction)
    db.commit()
    db.close()

app.dependency_overrides[get_current_user]=override_get_current_user
fake_data()

def test_get_data():
    response = client.get('/transactions')
    assert response.status_code == status.HTTP_200_OK

def test_specific_data():
    response = client.get('/transactions/11')
    assert response.status_code == status.HTTP_200_OK

def test_create():
    request_data = {
        "title":"game",
        "amount":500,
        "type":"expense",
        "category":"Entertainment",
        "date":"2026-12-16"
    }
    response = client.post('/transactions',json=request_data)
    assert response.status_code == status.HTTP_201_CREATED

def test_update():
    request_data={
        "title":"movie",
    }
    response=client.put('/transactions/11',json=request_data)
    assert response.status_code==status.HTTP_201_CREATED

def test_delete():
    response=client.delete('/transactions/11')
    assert response.status_code==status.HTTP_200_OK