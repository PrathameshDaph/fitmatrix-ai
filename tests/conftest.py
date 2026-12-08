import pytest
from app import create_app
from app.extensions import db

@pytest.fixture
def app(tmp_path):
    app=create_app({"TESTING":True,"WTF_CSRF_ENABLED":False,"SQLALCHEMY_DATABASE_URI":f"sqlite:///{tmp_path/'test.db'}","SECRET_KEY":"test"})
    yield app
    with app.app_context():db.session.remove(); db.drop_all()

@pytest.fixture
def client(app):return app.test_client()

@pytest.fixture
def user(app):
    from app.models import User
    with app.app_context():
        row=User(name="Test User",email="test@example.com",age=22,equipment="bodyweight, mat",goal="general fitness",workout_minutes=30)
        row.set_password("long-enough-test-password"); db.session.add(row); db.session.commit()
        return row.id
