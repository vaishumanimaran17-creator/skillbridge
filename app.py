
import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "skillbridge-development-key"
)

database_url = os.environ.get("DATABASE_URL", "sqlite:///skillbridge.db")

if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql+psycopg2://", 1)

elif database_url.startswith("postgresql://"):
    database_url = database_url.replace("postgresql://", "postgresql+psycopg2://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# DATABASE MODELS

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class Skill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    skill_name = db.Column(db.String(100), nullable=False)
    skill_type = db.Column(db.String(20), nullable=False)


# CREATE DATABASE TABLES

with app.app_context():
    db.create_all()


# HOME PAGE

@app.route("/")
def home():
    return render_template("index.html")


# REGISTRATION

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not name or not email or not password:
            flash("Please fill in all fields.")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered. Please log in.")
            return redirect(url_for("login"))

        new_user = User(
            name=name,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful! Please log in.")
        return redirect(url_for("login"))

    return render_template("register.html")


# LOGIN

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            session["user_name"] = user.name
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# DASHBOARD

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    my_skills = Skill.query.filter_by(
        user_id=session["user_id"]
    ).all()

    other_skills = Skill.query.filter(
        Skill.user_id != session["user_id"]
    ).all()

    return render_template(
        "dashboard.html",
        my_skills=my_skills,
        other_skills=other_skills
    )


# ADD A SKILL

@app.route("/add-skill", methods=["POST"])
def add_skill():
    if "user_id" not in session:
        return redirect(url_for("login"))

    skill_name = request.form["skill_name"].strip()
    skill_type = request.form["skill_type"]

    if skill_name and skill_type in ["Teach", "Learn"]:
        skill = Skill(
            user_id=session["user_id"],
            skill_name=skill_name,
            skill_type=skill_type
        )

        db.session.add(skill)
        db.session.commit()

    return redirect(url_for("dashboard"))


# LOGOUT

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# SMART SKILL MATCHING

@app.route("/matches")
def matches():
    if "user_id" not in session:
        return redirect(url_for("login"))

    current_user_id = session["user_id"]

    my_teaching = Skill.query.filter_by(
        user_id=current_user_id,
        skill_type="Teach"
    ).all()

    my_learning = Skill.query.filter_by(
        user_id=current_user_id,
        skill_type="Learn"
    ).all()

    all_skills = Skill.query.filter(
        Skill.user_id != current_user_id
    ).all()

    matches_found = []

    for teach_skill in my_teaching:
        for learn_skill in my_learning:
            for other_skill in all_skills:
                if (
                    other_skill.skill_type == "Teach"
                    and other_skill.skill_name.strip().lower()
                    == learn_skill.skill_name.strip().lower()
                ):
                    for other_learning in all_skills:
                        if (
                            other_learning.user_id == other_skill.user_id
                            and other_learning.skill_type == "Learn"
                            and other_learning.skill_name.strip().lower()
                            == teach_skill.skill_name.strip().lower()
                        ):
                            matches_found.append({
                                "user_id": other_skill.user_id,
                                "teaches": other_skill.skill_name,
                                "learns": other_learning.skill_name
                            })

    return render_template(
        "matches.html",
        matches=matches_found
    )

if __name__ == "__main__":
    app.run(debug=True)
