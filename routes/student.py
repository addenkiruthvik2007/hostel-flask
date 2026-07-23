from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from extensions import db
from helpers import student_required
from models import Complaint, Fee, Notice, Room

student_bp = Blueprint("student", __name__)


@student_bp.before_request
@login_required
@student_required
def guard():
    pass


@student_bp.route("/")
def overview():
    s = current_user.student
    complaints = Complaint.query.filter_by(student_id=s.id).order_by(Complaint.created_at.desc()).limit(4).all()
    fees = Fee.query.filter_by(student_id=s.id).all()
    notices = Notice.query.filter(Notice.audience.in_(["all", "students"])).order_by(Notice.created_at.desc()).limit(3).all()

    open_complaints = sum(1 for c in complaints if c.status in ("open", "in_progress"))
    pending_amount = sum(f.amount for f in fees if f.status != "paid")

    return render_template(
        "student/overview.html",
        student=s, complaints=complaints, notices=notices,
        open_complaints=open_complaints, pending_amount=pending_amount,
    )


@student_bp.route("/profile", methods=["GET", "POST"])
def profile():
    s = current_user.student
    if request.method == "POST":
        current_user.phone = request.form.get("phone", "").strip()
        s.guardian_name = request.form.get("guardian_name", "").strip()
        s.guardian_phone = request.form.get("guardian_phone", "").strip()
        s.address = request.form.get("address", "").strip()
        s.blood_group = request.form.get("blood_group", "").strip()
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("student.profile"))
    return render_template("student/profile.html", student=s)


@student_bp.route("/room")
def room():
    return render_template("student/room.html", student=current_user.student)


@student_bp.route("/room/book", methods=["GET", "POST"])
def book_room():
    s = current_user.student

    if s.room_id:
        flash("You already have a confirmed room.", "error")
        return redirect(url_for("student.room"))

    if request.method == "POST":
        room_id = int(request.form["room_id"])
        chosen = db.session.get(Room, room_id)
        if not chosen or chosen.occupied_count >= chosen.capacity:
            flash("Sorry, that room just filled up. Please pick another.", "error")
            return redirect(url_for("student.book_room"))

        s.requested_room_id = room_id
        s.verification_status = "pending"
        db.session.commit()
        flash("Room request sent. The hostel office will verify your details and confirm shortly.", "success")
        return redirect(url_for("student.room"))

    available_rooms = [r for r in Room.query.order_by(Room.block, Room.room_number).all() if r.occupied_count < r.capacity]
    return render_template("student/book_room.html", rooms=available_rooms)


@student_bp.route("/room/cancel-request", methods=["POST"])
def cancel_room_request():
    s = current_user.student
    s.requested_room_id = None
    s.verification_status = "unverified"
    db.session.commit()
    flash("Room request cancelled.", "success")
    return redirect(url_for("student.room"))


@student_bp.route("/complaints", methods=["GET", "POST"])
def complaints():
    s = current_user.student
    if request.method == "POST":
        c = Complaint(
            student_id=s.id,
            category=request.form["category"],
            title=request.form["title"].strip(),
            description=request.form["description"].strip(),
            priority=request.form.get("priority", "medium"),
        )
        db.session.add(c)
        db.session.commit()
        flash("Complaint submitted.", "success")
        return redirect(url_for("student.complaints"))

    all_complaints = Complaint.query.filter_by(student_id=s.id).order_by(Complaint.created_at.desc()).all()
    return render_template("student/complaints.html", complaints=all_complaints)


@student_bp.route("/fees")
def fees():
    s = current_user.student
    fee_list = Fee.query.filter_by(student_id=s.id).order_by(Fee.due_date.desc()).all()
    total_due = sum(f.amount for f in fee_list if f.status != "paid")
    return render_template("student/fees.html", fees=fee_list, total_due=total_due)


@student_bp.route("/notices")
def notices():
    notice_list = Notice.query.filter(Notice.audience.in_(["all", "students"])) \
        .order_by(Notice.is_pinned.desc(), Notice.created_at.desc()).all()
    return render_template("student/notices.html", notices=notice_list)