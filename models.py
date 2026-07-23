from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


class User(UserMixin, db.Model):
    """Every logged-in person: a student or an admin (warden)."""
    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(20), nullable=False, default="student")  # student | admin
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    student = db.relationship("Student", backref="user", uselist=False, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == "admin"


class Room(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    room_number = db.Column(db.String(20), unique=True, nullable=False)
    block = db.Column(db.String(20), nullable=False)
    floor = db.Column(db.Integer, nullable=False, default=1)
    room_type = db.Column(db.String(20), nullable=False, default="double")  # single/double/triple/dormitory
    capacity = db.Column(db.Integer, nullable=False, default=2)
    monthly_rent = db.Column(db.Float, nullable=False, default=0)
    amenities = db.Column(db.String(255))  # comma-separated

    @property
    def occupied_count(self):
        return Student.query.filter_by(room_id=self.id).count()

    @property
    def status(self):
        if self.occupied_count >= self.capacity:
            return "full"
        return "available"

    @property
    def amenities_list(self):
        return [a.strip() for a in (self.amenities or "").split(",") if a.strip()]


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
    roll_number = db.Column(db.String(40), unique=True, nullable=False)
    course = db.Column(db.String(120), nullable=False)
    year_of_study = db.Column(db.Integer, nullable=False, default=1)
    room_id = db.Column(db.Integer, db.ForeignKey("room.id"))              # confirmed room (set on approval)
    requested_room_id = db.Column(db.Integer, db.ForeignKey("room.id"))     # room the student picked, awaiting review
    verification_status = db.Column(db.String(20), nullable=False, default="unverified")
    # unverified -> just registered, hasn't requested a room yet
    # pending    -> requested a room, waiting on admin review
    # verified   -> admin approved, room_id is set
    # rejected   -> admin rejected the request, student can request again
    guardian_name = db.Column(db.String(120))
    guardian_phone = db.Column(db.String(20))
    address = db.Column(db.String(255))
    blood_group = db.Column(db.String(10))
    status = db.Column(db.String(20), default="active")
    admission_date = db.Column(db.Date, default=datetime.utcnow)

    room = db.relationship("Room", foreign_keys=[room_id])
    requested_room = db.relationship("Room", foreign_keys=[requested_room_id])

    complaints = db.relationship("Complaint", backref="student", cascade="all, delete-orphan")
    fees = db.relationship("Fee", backref="student", cascade="all, delete-orphan")


class Complaint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    category = db.Column(db.String(30), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(20), nullable=False, default="medium")
    status = db.Column(db.String(20), nullable=False, default="open")  # open/in_progress/resolved/rejected
    admin_response = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Enquiry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    course_interested = db.Column(db.String(120))
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="new")  # new/contacted/closed
    admin_response = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Notice(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    content = db.Column(db.Text, nullable=False)
    audience = db.Column(db.String(20), nullable=False, default="all")  # all/students/admins
    is_pinned = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Fee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    semester = db.Column(db.String(60), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    paid_date = db.Column(db.Date)
    status = db.Column(db.String(20), nullable=False, default="pending")  # pending/paid/overdue
    receipt_number = db.Column(db.String(60))