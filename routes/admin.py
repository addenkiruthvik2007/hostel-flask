from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required

from extensions import db
from helpers import admin_required
from models import User, Student, Room, Complaint, Enquiry, Notice, Fee

admin_bp = Blueprint("admin", __name__)


@admin_bp.before_request
@login_required
@admin_required
def guard():
    pass


@admin_bp.route("/")
def overview():
    total_students = Student.query.count()
    total_rooms = Room.query.count()
    open_complaints = Complaint.query.filter(Complaint.status.in_(["open", "in_progress"])).count()
    new_enquiries = Enquiry.query.filter_by(status="new").count()
    pending_verifications = Student.query.filter_by(verification_status="pending").count()
    recent_complaints = Complaint.query.order_by(Complaint.created_at.desc()).limit(5).all()

    rooms = Room.query.all()
    blocks = {}
    for r in rooms:
        b = blocks.setdefault(r.block, {"block": r.block, "occupied": 0, "capacity": 0})
        b["occupied"] += r.occupied_count
        b["capacity"] += r.capacity

    return render_template(
        "admin/overview.html",
        total_students=total_students, total_rooms=total_rooms,
        open_complaints=open_complaints, new_enquiries=new_enquiries,
        pending_verifications=pending_verifications,
        recent_complaints=recent_complaints, blocks=list(blocks.values()),
    )


@admin_bp.route("/students")
def students():
    q = request.args.get("q", "").strip().lower()
    query = Student.query.join(User)
    if q:
        query = query.filter(
            db.or_(
                User.full_name.ilike(f"%{q}%"),
                Student.roll_number.ilike(f"%{q}%"),
                Student.course.ilike(f"%{q}%"),
            )
        )
    student_list = query.order_by(User.full_name).all()
    rooms = Room.query.order_by(Room.room_number).all()
    return render_template("admin/students.html", students=student_list, rooms=rooms, q=q)


@admin_bp.route("/students/<int:student_id>/assign-room", methods=["POST"])
def assign_room(student_id):
    student = db.session.get(Student, student_id) or abort_404()
    room_id = request.form.get("room_id") or None
    student.room_id = int(room_id) if room_id else None
    student.verification_status = "verified" if room_id else "unverified"
    student.requested_room_id = None
    db.session.commit()
    flash(f"Room updated for {student.user.full_name}.", "success")
    return redirect(url_for("admin.students"))


@admin_bp.route("/verifications")
def verifications():
    pending = Student.query.filter_by(verification_status="pending").order_by(Student.admission_date).all()
    return render_template("admin/verifications.html", students=pending)


@admin_bp.route("/verifications/<int:student_id>/approve", methods=["POST"])
def approve_verification(student_id):
    student = db.session.get(Student, student_id) or abort_404()
    room = student.requested_room

    if not room:
        flash("This student hasn't requested a room.", "error")
        return redirect(url_for("admin.verifications"))

    if room.occupied_count >= room.capacity:
        flash(f"Room {room.room_number} filled up before you approved this. Ask the student to pick another.", "error")
        return redirect(url_for("admin.verifications"))

    student.room_id = room.id
    student.requested_room_id = None
    student.verification_status = "verified"
    db.session.commit()
    flash(f"{student.user.full_name} confirmed in room {room.room_number}.", "success")
    return redirect(url_for("admin.verifications"))


@admin_bp.route("/verifications/<int:student_id>/reject", methods=["POST"])
def reject_verification(student_id):
    student = db.session.get(Student, student_id) or abort_404()
    student.requested_room_id = None
    student.verification_status = "rejected"
    db.session.commit()
    flash(f"Request from {student.user.full_name} was rejected. They can request another room.", "success")
    return redirect(url_for("admin.verifications"))


@admin_bp.route("/rooms", methods=["GET", "POST"])
def rooms():
    if request.method == "POST":
        room = Room(
            room_number=request.form["room_number"].strip(),
            block=request.form["block"].strip(),
            floor=int(request.form.get("floor", 1)),
            room_type=request.form.get("room_type", "double"),
            capacity=int(request.form.get("capacity", 2)),
            monthly_rent=float(request.form.get("monthly_rent") or 0),
            amenities=request.form.get("amenities", "").strip(),
        )
        db.session.add(room)
        db.session.commit()
        flash("Room added.", "success")
        return redirect(url_for("admin.rooms"))

    room_list = Room.query.order_by(Room.block, Room.room_number).all()
    return render_template("admin/rooms.html", rooms=room_list)


@admin_bp.route("/complaints", methods=["GET", "POST"])
def complaints():
    if request.method == "POST":
        c = db.session.get(Complaint, int(request.form["complaint_id"]))
        c.status = request.form["status"]
        c.admin_response = request.form.get("admin_response", "").strip()
        db.session.commit()
        flash("Complaint updated.", "success")
        return redirect(url_for("admin.complaints", status=request.args.get("status", "all")))

    status_filter = request.args.get("status", "all")
    query = Complaint.query
    if status_filter != "all":
        query = query.filter_by(status=status_filter)
    complaint_list = query.order_by(Complaint.created_at.desc()).all()
    return render_template("admin/complaints.html", complaints=complaint_list, status_filter=status_filter)


@admin_bp.route("/enquiries", methods=["GET", "POST"])
def enquiries():
    if request.method == "POST":
        e = db.session.get(Enquiry, int(request.form["enquiry_id"]))
        e.status = request.form["status"]
        e.admin_response = request.form.get("admin_response", "").strip()
        db.session.commit()
        flash("Enquiry updated.", "success")
        return redirect(url_for("admin.enquiries", status=request.args.get("status", "all")))

    status_filter = request.args.get("status", "all")
    query = Enquiry.query
    if status_filter != "all":
        query = query.filter_by(status=status_filter)
    enquiry_list = query.order_by(Enquiry.created_at.desc()).all()
    return render_template("admin/enquiries.html", enquiries=enquiry_list, status_filter=status_filter)


@admin_bp.route("/fees", methods=["GET", "POST"])
def fees():
    if request.method == "POST":
        due = datetime.strptime(request.form["due_date"], "%Y-%m-%d").date()
        status = request.form.get("status", "pending")
        fee = Fee(
            student_id=int(request.form["student_id"]),
            semester=request.form["semester"].strip(),
            amount=float(request.form["amount"]),
            due_date=due,
            status=status,
            receipt_number=request.form.get("receipt_number", "").strip() or None,
            paid_date=date.today() if status == "paid" else None,
        )
        db.session.add(fee)
        db.session.commit()
        flash("Fee record added.", "success")
        return redirect(url_for("admin.fees"))

    fee_list = Fee.query.order_by(Fee.due_date.desc()).all()
    student_list = Student.query.join(User).order_by(User.full_name).all()
    return render_template("admin/fees.html", fees=fee_list, students=student_list)


@admin_bp.route("/fees/<int:fee_id>/mark-paid", methods=["POST"])
def mark_fee_paid(fee_id):
    fee = db.session.get(Fee, fee_id)
    fee.status = "paid"
    fee.paid_date = date.today()
    db.session.commit()
    flash("Marked as paid.", "success")
    return redirect(url_for("admin.fees"))


@admin_bp.route("/notices", methods=["GET", "POST"])
def notices():
    if request.method == "POST":
        n = Notice(
            title=request.form["title"].strip(),
            content=request.form["content"].strip(),
            audience=request.form.get("audience", "all"),
            is_pinned=bool(request.form.get("is_pinned")),
        )
        db.session.add(n)
        db.session.commit()
        flash("Notice posted.", "success")
        return redirect(url_for("admin.notices"))

    notice_list = Notice.query.order_by(Notice.is_pinned.desc(), Notice.created_at.desc()).all()
    return render_template("admin/notices.html", notices=notice_list)


@admin_bp.route("/notices/<int:notice_id>/delete", methods=["POST"])
def delete_notice(notice_id):
    n = db.session.get(Notice, notice_id)
    db.session.delete(n)
    db.session.commit()
    flash("Notice removed.", "success")
    return redirect(url_for("admin.notices"))


def abort_404():
    from flask import abort
    abort(404)