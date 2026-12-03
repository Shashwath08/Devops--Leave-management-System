import os
import tempfile
import pytest
from app import create_app, db, User

@pytest.fixture()
def client():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    app = create_app()
    app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{path}",
        SECRET_KEY="test-secret"
    )
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            user = User(name="Test Employee", email="employee@example.com", role="employee")
            user.set_password("Password123")
            db.session.add(user)
            admin = User(name="Test Admin", email="admin@example.com", role="admin")
            admin.set_password("Password123")
            db.session.add(admin)
            db.session.commit()
        yield client
    os.unlink(path)

def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200

def test_employee_can_login(client):
    response = client.post("/login", data={
        "email": "employee@example.com",
        "password": "Password123"
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Dashboard" in response.data
