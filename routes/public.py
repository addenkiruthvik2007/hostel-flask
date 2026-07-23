from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user

from extensions import db
from models import User, Student, Enquiry

public_bp = Blueprint("public", __name__)

ADMIN_SIGNUP_CODE = "warden2026"  # change this before real use


@public_bp.route("/")
def home():
    return render_template("public/index.html")


@public_bp.route("/enquiry", methods=["GET", "POST"])
def enquiry():
    if request.method == "POST":
        e = Enquiry(
            name=request.form["name"].strip(),
            email=request.form["email"].strip(),
            phone=request.form["phone"].strip(),
            course_interested=request.form.get("course_interested", "").strip(),
            message=request.form["message"].strip(),
        )
        db.session.add(e)
        db.session.commit()
        flash("Your enquiry has been sent. The hostel office will get back to you soon.", "success")
        return redirect(url_for("public.home"))
    return render_template("public/enquiry.html")


@public_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin.overview") if current_user.is_admin else url_for("student.overview"))

    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash(f"Welcome back, {user.full_name.split(' ')[0]}.", "success")
            return redirect(url_for("admin.overview") if user.is_admin else url_for("student.overview"))
        flash("Incorrect email or password.", "error")
    return render_template("public/login.html")


@public_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        role = request.form.get("role", "student")
        email = request.form["email"].strip().lower()

        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "error")
            return render_template("public/register.html")

        if role == "admin" and request.form.get("admin_code") != ADMIN_SIGNUP_CODE:
            flash("Invalid warden invite code.", "error")
            return render_template("public/register.html")

        user = User(
            role=role,
            full_name=request.form["full_name"].strip(),
            email=email,
            phone=request.form.get("phone", "").strip(),
        )
        user.set_password(request.form["password"])
        db.session.add(user)
        db.session.flush()  # get user.id before commit

        if role == "student":
            if Student.query.filter_by(roll_number=request.form["roll_number"].strip()).first():
                db.session.rollback()
                flash("That roll number is already registered.", "error")
                return render_template("public/register.html")
            student = Student(
                user_id=user.id,
                roll_number=request.form["roll_number"].strip(),
                course=request.form["course"].strip(),
                year_of_study=int(request.form.get("year_of_study", 1)),
            )
            db.session.add(student)

        db.session.commit()
        login_user(user)
        flash("Account created. Welcome to HostelOS.", "success")
        return redirect(url_for("admin.overview") if role == "admin" else url_for("student.overview"))

    return render_template("public/register.html")


@public_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You've been logged out.", "success")
    return redirect(url_for("public.home"))
