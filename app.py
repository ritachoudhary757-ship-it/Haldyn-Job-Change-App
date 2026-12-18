
import os
from datetime import datetime, date
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "change-me-before-deploy"
)

database_url = os.environ.get(
    "DATABASE_URL", "sqlite:///jobchange.db"
)

if database_url.startswith("postgres://"):
    database_url = database_url.replace(
        "postgres://", "postgresql://", 1
    )

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ACTUAL HALDYN GLASS PRODUCTION LINES
PLANT_LINES = ["30", "31", "32", "34", "35", "41", "42", "44", "45"]

FIELDS = [
    ("job_name", "Job / Bottle Name"),
    ("job_on_date", "Job ON Date"),
    ("job_off_date", "Job OFF Date"),
    ("design_weight", "Design Weight (g)"),
    ("operational_weight", "Operational Weight (g)"),
    ("finish", "Finish"),
    ("speed_bpm", "Speed (BPM)"),
    ("process", "Process"),
    ("feeder_type", "Feeder Type"),
    ("orifice_ring", "Orifice Ring (mm)"),
    ("tube_height", "Tube Height (inches)"),
    ("plunger_height", "Plunger Height (inches)"),
    ("shear_cam", "Shear Cam"),
    ("plunger_cam", "Plunger Cam"),
    ("scoop_size", "Scoop Size"),
    ("trough_size", "Trough Size"),
    ("deflector", "Deflector (inches)"),
    ("event_timing", "Event Timing"),
    ("blank_close", "Blank Close"),
    ("blank_cooling", "Blank Cooling"),
    ("funnel", "Funnel"),
    ("plunger_up", "Plunger Up"),
    ("baffle_down_1", "Baffle Down 1"),
    ("settle_blow", "Settle Blow"),
    ("baffle_down_2", "Baffle Down 2"),
    ("counter_blow", "Counter Blow"),
    ("blank_open", "Blank Open"),
    ("plunger_down", "Plunger Down"),
    ("invert", "Invert"),
    ("nr_open", "N/R Open"),
    ("revert", "Revert"),
    ("mold_close", "Mould Close"),
    ("blow_head", "Blow Head"),
    ("final_blow", "Final Blow"),
    ("finish_cooling", "Finish Cooling"),
    ("verti_flow", "Verti Flow"),
    ("mold_open", "Mould Open"),
    ("take_out_in", "Take Out In"),
    ("take_out_out", "Take Out Out"),
    ("tong_close", "Tong Close"),
    ("blank_side", "Blank Side"),
    ("blow_side", "Blow Side"),
    ("firing_order", "Firing Order"),
    ("conveyor_order", "Conveyor Order"),
    ("machine_setting", "Machine Setting"),
    ("final_blow_pressure", "Final Blow Pressure (bar)"),
    ("settle_blow_pressure", "Settle Blow Pressure (bar)"),
    ("counter_blow_pressure", "Counter Blow Pressure (bar)"),
    ("plunger_up_pressure", "Plunger Up Pressure (bar)"),
    ("cooling_blower_pressure", "Cooling Blower Pressure (mmH2O)"),
    ("finish_cooling_pressure", "Finish Cooling Pressure (bar)"),
    ("machine_phase", "Machine Phase"),
    ("distributor_phase", "Distributor Phase"),
    ("pusher_phase", "Pusher Phase"),
    ("blank_holder", "Blank Holder"),
    ("mould_holder", "Mould Holder"),
    ("neck_ring_arm", "Neck Ring Arm"),
    ("funnel_arm", "Funnel Arm"),
    ("pocket_size", "Pocket Size / Plain"),
    ("blank_contact", "Blank Contact"),
    ("reheat", "Reheat"),
    ("blow_contact", "Blow Contact"),
    ("process_time", "Process Time"),
    ("he_coating", "HE Coating (Y/N)"),
    ("ce_coating", "CE Coating (Y/N)"),
    ("dfe", "DFE (Y/N)"),
    ("cross_conveyor", "Cross Conveyor / Speed"),
    ("stacker_speed", "Stacker Speed"),
    ("lehr_speed", "Lehr Speed"),
    ("defects_actions", "Defects / Corrective Actions"),
    ("remarks", "Remarks")
]


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(
        db.String(80), unique=True, nullable=False
    )

    password_hash = db.Column(
        db.String(255), nullable=False
    )

    role = db.Column(
        db.String(20), default="user", nullable=False
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(
            self.password_hash, password
        )


class Line(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(40), unique=True, nullable=False
    )

    active_card_id = db.Column(
        db.Integer, nullable=True
    )


class Card(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    card_no = db.Column(
        db.String(40), unique=True, nullable=False
    )

    line_id = db.Column(
        db.Integer, db.ForeignKey("line.id"), nullable=False
    )

    job_name = db.Column(
        db.String(150), nullable=False
    )

    job_on = db.Column(
        db.Date, nullable=False, default=date.today
    )

    job_off = db.Column(
        db.Date, nullable=True
    )

    created_at = db.Column(
        db.DateTime, default=datetime.utcnow, nullable=False
    )

    created_by = db.Column(
        db.String(80), nullable=False
    )

    status = db.Column(
        db.String(20), default="CURRENT", nullable=False
    )

    params = db.Column(
        db.JSON, nullable=False, default=dict
    )

    line = db.relationship("Line")

    def val(self, key):
        return (self.params or {}).get(key, "")


def auth(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        if "uid" not in session:
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapped


@app.context_processor
def inject():
    return {"FIELDS": FIELDS}


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        user = User.query.filter_by(
            username=username
        ).first()

        if user and user.check_password(password):

            session.update(
                uid=user.id,
                username=user.username,
                role=user.role
            )

            return redirect("/")

        flash(
            "Incorrect username or password",
            "danger"
        )

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/")
@auth
def dashboard():

    lines = Line.query.filter(
        Line.name.in_(PLANT_LINES)
    ).order_by(Line.name).all()

    for line in lines:
        line.current = (
            db.session.get(Card, line.active_card_id)
            if line.active_card_id else None
        )

    count = Card.query.filter(
        Card.created_at >= datetime.combine(
            date.today(), datetime.min.time()
        )
    ).count()

    return render_template(
        "dashboard.html",
        lines=lines,
        count=count
    )


@app.route("/new", methods=["GET", "POST"])
@auth
def new_card():

    lines = Line.query.filter(
        Line.name.in_(PLANT_LINES)
    ).order_by(Line.name).all()

    if request.method == "POST":

        line = db.session.get(
            Line, int(request.form["line_id"])
        )

        if not line or line.name not in PLANT_LINES:
            flash("Select a valid production line", "danger")
            return redirect("/new")

        params = {
            key: request.form.get(key, "").strip()
            for key, label in FIELDS
        }

        job_name = params.get("job_name") or "Unnamed Job"

        job_on = date.fromisoformat(
            params.get("job_on_date")
            or date.today().isoformat()
        )

        old_card = (
            db.session.get(Card, line.active_card_id)
            if line.active_card_id else None
        )

        if old_card:
            old_card.status = "COMPLETED"
            old_card.job_off = job_on

        card = Card(
            card_no=(
                f"JC-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
                f"-{line.id}"
            ),
            line_id=line.id,
            job_name=job_name,
            job_on=job_on,
            created_by=session["username"],
            status="CURRENT",
            params=params
        )

        db.session.add(card)
        db.session.flush()

        line.active_card_id = card.id

        db.session.commit()

        flash(
            f"Saved {card.card_no}; new job is current on Line {line.name}",
            "success"
        )

        return redirect(
            url_for("detail", cid=card.id)
        )

    return render_template(
        "new.html",
        lines=lines,
        today=date.today().isoformat()
    )


@app.route("/history")
@auth
def history():

    query = Card.query.join(Line).filter(
        Line.name.in_(PLANT_LINES)
    )

    line_id = request.args.get("line", type=int)
    term = request.args.get("q", "").strip()

    if line_id:
        query = query.filter_by(line_id=line_id)

    if term:
        query = query.filter(
            Card.job_name.ilike(f"%{term}%")
        )

    cards = query.order_by(
        Card.created_at.desc()
    ).limit(500).all()

    return render_template(
        "history.html",
        cards=cards,
        lines=Line.query.filter(
            Line.name.in_(PLANT_LINES)
        ).order_by(Line.name).all(),
        line_id=line_id,
        term=term
    )


@app.route("/card/<int:cid>")
@auth
def detail(cid):

    card = db.session.get(Card, cid)

    if not card:
        return "Card not found", 404

    return render_template(
        "detail.html",
        c=card
    )


# FIRST ADMIN SETUP
@app.route("/admin/setup", methods=["GET", "POST"])
@app.route("/setup", methods=["GET", "POST"])
def setup():

    if User.query.count() > 0:
        return (
            "Setup already completed. Please login or ask your administrator.",
            403
        )

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        if not username:
            flash("Username is required", "danger")
            return render_template("setup.html")

        if len(password) < 10:
            flash(
                "Password must be at least 10 characters",
                "danger"
            )
            return render_template("setup.html")

        user = User(
            username=username,
            role="admin"
        )

        user.set_password(password)

        db.session.add(user)

        # ADD ONLY THE ACTUAL PLANT LINES
        for line_name in PLANT_LINES:
            if not Line.query.filter_by(
                name=line_name
            ).first():
                db.session.add(
                    Line(name=line_name)
                )

        db.session.commit()

        flash(
            "Admin created. Please login.",
            "success"
        )

        return redirect("/login")

    return render_template("setup.html")


@app.route("/admin/add-user", methods=["GET", "POST"])
@auth
def add_user():

    if session.get("role") != "admin":
        return "Admin only", 403

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]
        role = request.form.get("role", "user")

        if role not in ["user", "admin"]:
            role = "user"

        if User.query.filter_by(
            username=username
        ).first():

            flash("Username already exists", "danger")

        elif len(password) < 10:

            flash(
                "Password must be at least 10 characters",
                "danger"
            )

        else:

            user = User(
                username=username,
                role=role
            )

            user.set_password(password)

            db.session.add(user)
            db.session.commit()

            flash("User added", "success")

            return redirect("/")

    return render_template("add_user.html")


# AUTOMATIC DATABASE TABLE CREATION ON RENDER
with app.app_context():
    db.create_all()

    # Ensure actual plant lines exist even if setup was already done
    for line_name in PLANT_LINES:
        existing_line = Line.query.filter_by(
            name=line_name
        ).first()

        if not existing_line:
            db.session.add(Line(name=line_name))

    db.session.commit()


if __name__ == "__main__":
    app.run(debug=True)
