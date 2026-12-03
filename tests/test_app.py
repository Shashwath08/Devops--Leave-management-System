import pytest

from app import create_app, db, User


@pytest.fixture()
def client():
    app = create_app({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "SECRET_KEY": "test-secret"
    })

    with app.test_client() as client:
        with app.app_context():
            db.create_all()

            user = User(
                name="Test Employee",
                email="employee@example.com",
                role="employee"
            )
            user.set_password("Password123")

            admin = User(
                name="Test Admin",
                email="admin@example.com",
                role="admin"
            )
            admin.set_password("Password123")

            db.session.add_all([user, admin])
            db.session.commit()

        yield client

        with app.app_context():
            db.session.remove()
            db.drop_all()


def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200


def test_employee_can_login(client):
    response = client.post(
        "/login",
        data={
            "email": "employee@example.com",
            "password": "Password123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Dashboard" in response.data