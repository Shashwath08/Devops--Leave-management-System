import os
from datetime import date
from functools import wraps

from flask import Flask, render_template, redirect, url_for, flash
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user,
    login_required, current_user
)
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import (
    StringField, PasswordField, SelectField,
    DateField, TextAreaField, SubmitField
)
from wtforms.validators import (
    DataRequired, Email, Length, EqualTo
)
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "login"


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="employee")

    leaves = db.relationship("LeaveRequest", backref="employee", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class LeaveRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    leave_type = db.Column(db.String(40), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Pending")
    admin_comment = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


class RegisterForm(FlaskForm):
    name = StringField("Full name", validators=[
        DataRequired(), Length(max=100)
    ])
    email = StringField("Email", validators=[
        DataRequired(), Email(), Length(max=120)
    ])
    password = PasswordField("Password", validators=[
        DataRequired(), Length(min=8)
    ])
    confirm = PasswordField("Confirm password", validators=[
        DataRequired(), EqualTo("password")
    ])
    submit = SubmitField("Create account")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign in")


class LeaveForm(FlaskForm):
    leave_type = SelectField("Leave type", choices=[
        ("Casual", "Casual leave"),
        ("Sick", "Sick leave"),
        ("Earned", "Earned leave")
    ], validators=[DataRequired()])

    start_date = DateField("From", validators=[DataRequired()])
    end_date = DateField("To", validators=[DataRequired()])

    reason = TextAreaField("Reason", validators=[
        DataRequired(), Length(min=5, max=1000)
    ])

    submit = SubmitField("Submit request")


class DecisionForm(FlaskForm):
    comment = StringField("Admin comment", validators=[
        Length(max=500)
    ])
    submit = SubmitField("Update request")


def create_app(test_config=None):
    app = Flask(__name__)

    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY", "dev-only-change-this-secret"
    )

    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL",
        "mysql+pymysql://leave_user:leave_pass@localhost:3306/leave_db"
    )

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Apply custom configuration BEFORE initializing SQLAlchemy.
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    def admin_required(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role != "admin":
                flash("You do not have permission to access that page.", "error")
                return redirect(url_for("dashboard"))

            return view(*args, **kwargs)

        return wrapped

    @app.route("/")
    def index():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))

        return redirect(url_for("login"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        form = RegisterForm()

        if form.validate_on_submit():

            if User.query.filter_by(
                email=form.email.data.lower()
            ).first():

                flash("An account with that email already exists.", "error")

            else:
                user = User(
                    name=form.name.data.strip(),
                    email=form.email.data.lower(),
                    role="employee"
                )

                user.set_password(form.password.data)

                db.session.add(user)
                db.session.commit()

                flash("Account created. Please sign in.", "success")

                return redirect(url_for("login"))

        return render_template("register.html", form=form)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        form = LoginForm()

        if form.validate_on_submit():

            user = User.query.filter_by(
                email=form.email.data.lower()
            ).first()

            if user and user.check_password(form.password.data):
                login_user(user)
                return redirect(url_for("dashboard"))

            flash("Invalid email or password.", "error")

        return render_template("login.html", form=form)

    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():

        if current_user.role == "admin":

            requests_list = LeaveRequest.query.order_by(
                LeaveRequest.created_at.desc()
            ).all()

        else:

            requests_list = LeaveRequest.query.filter_by(
                user_id=current_user.id
            ).order_by(
                LeaveRequest.created_at.desc()
            ).all()

        # Create the form and pass it to the dashboard template.
        decision_form = DecisionForm()

        return render_template(
            "dashboard.html",
            requests=requests_list,
            decision_form=decision_form
        )

    @app.route("/leave/apply", methods=["GET", "POST"])
    @login_required
    def apply_leave():

        form = LeaveForm()

        if form.validate_on_submit():

            if form.end_date.data < form.start_date.data:

                flash("End date cannot be earlier than start date.", "error")

            elif form.start_date.data < date.today():

                flash("Leave cannot start in the past.", "error")

            else:

                leave = LeaveRequest(
                    leave_type=form.leave_type.data,
                    start_date=form.start_date.data,
                    end_date=form.end_date.data,
                    reason=form.reason.data.strip(),
                    user_id=current_user.id
                )

                db.session.add(leave)
                db.session.commit()

                flash("Leave request submitted successfully.", "success")

                return redirect(url_for("dashboard"))

        return render_template("apply_leave.html", form=form)

    @app.route(
        "/admin/leave/<int:leave_id>/<decision>",
        methods=["POST"]
    )
    @admin_required
    def decide_leave(leave_id, decision):

        if decision not in ("approve", "reject"):
            flash("Invalid action.", "error")
            return redirect(url_for("dashboard"))

        leave = db.get_or_404(LeaveRequest, leave_id)

        if leave.status != "Pending":

            flash("This request has already been processed.", "error")

        else:

            form = DecisionForm()

            if form.validate_on_submit():

                if decision == "approve":
                    leave.status = "Approved"
                else:
                    leave.status = "Rejected"

                leave.admin_comment = form.comment.data.strip() or None

                db.session.commit()

                flash(
                    f"Leave request {leave.status.lower()}.",
                    "success"
                )

            else:
                flash("Invalid form submission. Please try again.", "error")

        return redirect(url_for("dashboard"))

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        print("Database tables created.")

    @app.cli.command("create-admin")
    def create_admin():
        import click

        email = click.prompt("Admin email")
        name = click.prompt("Admin name")

        password = click.prompt(
            "Admin password",
            hide_input=True,
            confirmation_prompt=True
        )

        if User.query.filter_by(email=email.lower()).first():
            print("That email already exists.")
            return

        admin = User(
            name=name,
            email=email.lower(),
            role="admin"
        )

        admin.set_password(password)

        db.session.add(admin)
        db.session.commit()

        print("Admin account created.")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)