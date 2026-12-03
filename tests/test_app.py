import pytest
from datetime import date

from app import create_app, db, User, LeaveRequest


@pytest.fixture()
def app():
    app = create_app({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "SECRET_KEY": "test-secret"
    })

    with app.app_context():
        db.create_all()

        employee = User(
            name="Test Employee",
            email="employee@example.com",
            role="employee"
        )
        employee.set_password("Password123")

        admin = User(
            name="Test Admin",
            email="admin@example.com",
            role="admin"
        )
        admin.set_password("Password123")

        db.session.add_all([employee, admin])
        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def login_employee(client):
    return client.post("/login", data={
        "email": "employee@example.com",
        "password": "Password123"
    }, follow_redirects=True)


def login_admin(client):
    return client.post("/login", data={
        "email": "admin@example.com",
        "password": "Password123"
    }, follow_redirects=True)


def create_leave(app):
    with app.app_context():
        employee = User.query.filter_by(
            email="employee@example.com"
        ).first()

        leave = LeaveRequest(
            leave_type="Casual",
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 11),
            reason="Personal work",
            user_id=employee.id
        )

        db.session.add(leave)
        db.session.commit()

        return leave.id


def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200


def test_employee_can_login(client):
    response = login_employee(client)

    assert response.status_code == 200
    assert b"Dashboard" in response.data


def test_employee_can_apply_for_leave(client, app):
    login_employee(client)

    response = client.post(
        "/leave/apply",
        data={
            "leave_type": "Casual",
            "start_date": "2026-12-10",
            "end_date": "2026-12-11",
            "reason": "Personal work"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    with app.app_context():
        leave = LeaveRequest.query.first()

        assert leave is not None
        assert leave.leave_type == "Casual"
        assert leave.status == "Pending"
        assert leave.reason == "Personal work"


def test_admin_can_view_leave_requests(client, app):
    leave_id = create_leave(app)

    login_admin(client)

    response = client.get("/dashboard")

    assert response.status_code == 200
    assert b"Personal work" in response.data


def test_admin_can_approve_leave(client, app):
    leave_id = create_leave(app)

    login_admin(client)

    response = client.post(
        f"/admin/leave/{leave_id}/approve",
        data={"comment": "Approved by admin"},
        follow_redirects=True
    )

    assert response.status_code == 200

    with app.app_context():
        leave = db.session.get(LeaveRequest, leave_id)

        assert leave.status == "Approved"


def test_admin_can_reject_leave(client, app):
    leave_id = create_leave(app)

    login_admin(client)

    response = client.post(
        f"/admin/leave/{leave_id}/reject",
        data={"comment": "Insufficient leave balance"},
        follow_redirects=True
    )

    assert response.status_code == 200

    with app.app_context():
        leave = db.session.get(LeaveRequest, leave_id)

        assert leave.status == "Rejected"


def test_employee_cannot_approve_leave(client, app):
    leave_id = create_leave(app)

    login_employee(client)

    response = client.post(
        f"/admin/leave/{leave_id}/approve",
        data={"comment": "Unauthorized attempt"},
        follow_redirects=True
    )

    assert response.status_code == 200

    with app.app_context():
        leave = db.session.get(LeaveRequest, leave_id)

        assert leave.status == "Pending"