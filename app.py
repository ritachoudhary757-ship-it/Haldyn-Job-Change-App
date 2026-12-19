
import os
import smtplib
from email.message import EmailMessage
from datetime import datetime, date
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, send_file
)
from flask_sqlalchemy import SQLAlchemy
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


# =====================================================
# FLASK CONFIGURATION
# =====================================================

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "haldyn-job-change-secret-2026"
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


# =====================================================
# FIXED LOGIN
# =====================================================

LOGIN_USERNAME = "INST"
LOGIN_PASSWORD = "INST@1234"


# =====================================================
# HALDYN GLASS PRODUCTION LINES
# =====================================================

PLANT_LINES = ["30", "31", "32", "34", "35", "41", "42", "44", "45"]


# =====================================================
# JOB CHANGE CARD FIELDS
# =====================================================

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


# =====================================================
# DATABASE MODELS
# =====================================================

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


# =====================================================
# EMAIL NOTIFICATION
# =====================================================

def send_job_change_email(card, line):

    mail_username = os.environ.get(
        "MAIL_USERNAME", ""
    ).strip()

    mail_password = os.environ.get(
        "MAIL_PASSWORD", ""
    ).strip()

    recipients_setting = os.environ.get(
        "MAIL_RECIPIENTS", ""
    ).strip()

    mail_server = os.environ.get(
        "MAIL_SERVER", "smtp.gmail.com"
    ).strip()

    mail_port = int(
        os.environ.get("MAIL_PORT", "587")
    )

    recipients = [
        email.strip()
        for email in recipients_setting.split(",")
        if email.strip()
    ]

    if not mail_username or not mail_password or not recipients:
        raise RuntimeError(
            "Email settings missing. Check Render Environment."
        )

    message = EmailMessage()

    message["Subject"] = (
        f"Haldyn Glass | New Job Change Card | "
        f"{card.card_no} | Line {line.name}"
    )

    message["From"] = mail_username
    message["To"] = ", ".join(recipients)

    details = [
        "HALDYN GLASS",
        "JOB CHANGE CARD NOTIFICATION",
        "",
        "A new Job Change Card has been created.",
        "",
        f"Card Number: {card.card_no}",
        f"Production Line: {line.name}",
        f"Job / Bottle Name: {card.job_name}",
        f"Job ON Date: {card.job_on}",
        f"Created By: {card.created_by}",
        f"Created At: {card.created_at}",
        f"Status: {card.status}",
        "",
        "JOB CHANGE PARAMETERS",
        "======================"
    ]

    for key, label in FIELDS:
        value = (card.params or {}).get(key, "")
        details.append(
            f"{label}: {value if value else '-'}"
        )

    message.set_content("\n".join(details))

    with smtplib.SMTP(
        mail_server, mail_port, timeout=25
    ) as smtp:

        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()

        smtp.login(
            mail_username,
            mail_password
        )

        smtp.send_message(message)


# =====================================================
# LOGIN REQUIRED
# =====================================================

def auth(function):
    @wraps(function)
    def wrapped(*args, **kwargs):

        if "logged_in" not in session:
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapped


# =====================================================
# MAKE FIELDS AVAILABLE TO HTML
# =====================================================

@app.context_processor
def inject():

    return {
        "FIELDS": FIELDS,
        "PLANT_LINES": PLANT_LINES
    }


# =====================================================
# LOGIN
# =====================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        if username == LOGIN_USERNAME and password == LOGIN_PASSWORD:

            session.clear()

            session["logged_in"] = True
            session["username"] = LOGIN_USERNAME
            session["role"] = "Instrumentation"

            return redirect(url_for("dashboard"))

        flash(
            "Incorrect username or password",
            "danger"
        )

    return render_template("login.html")


# =====================================================
# LOGOUT
# =====================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# =====================================================
# DASHBOARD
# =====================================================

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

    today_start = datetime.combine(
        date.today(), datetime.min.time()
    )

    count = Card.query.filter(
        Card.created_at >= today_start
    ).count()

    total_cards = Card.query.count()

    current_jobs = Card.query.filter_by(
        status="CURRENT"
    ).count()

    return render_template(
        "dashboard.html",
        lines=lines,
        count=count,
        total_cards=total_cards,
        current_jobs=current_jobs
    )


# =====================================================
# CREATE NEW JOB CHANGE CARD
# =====================================================

@app.route("/new", methods=["GET", "POST"])
@auth
def new_card():

    lines = Line.query.filter(
        Line.name.in_(PLANT_LINES)
    ).order_by(Line.name).all()

    if request.method == "POST":

        line_id = request.form.get(
            "line_id", type=int
        )

        line = (
            db.session.get(Line, line_id)
            if line_id else None
        )

        if not line or line.name not in PLANT_LINES:

            flash(
                "Select a valid production line",
                "danger"
            )

            return redirect(url_for("new_card"))

        params = {
            key: request.form.get(key, "").strip()
            for key, label in FIELDS
        }

        job_name = params.get(
            "job_name"
        ) or "Unnamed Job"

        try:

            job_on = date.fromisoformat(
                params.get("job_on_date")
                or date.today().isoformat()
            )

        except ValueError:

            flash(
                "Invalid Job ON Date",
                "danger"
            )

            return redirect(url_for("new_card"))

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

        # Save card to database first
        db.session.commit()

        # Send email only after successful database save
        try:

            send_job_change_email(card, line)

            flash(
                f"Saved {card.card_no}; email notification sent.",
                "success"
            )

        except Exception:

            app.logger.exception(
                "Job card saved, but email notification failed."
            )

            flash(
                f"Saved {card.card_no}, but email notification failed. "
                "Check Render email settings.",
                "warning"
            )

        return redirect(
            url_for("detail", cid=card.id)
        )

    return render_template(
        "new.html",
        lines=lines,
        today=date.today().isoformat()
    )


# =====================================================
# JOB CHANGE HISTORY
# =====================================================

@app.route("/history")
@auth
def history():

    query = Card.query.join(Line).filter(
        Line.name.in_(PLANT_LINES)
    )

    line_id = request.args.get(
        "line", type=int
    )

    term = request.args.get(
        "q", ""
    ).strip()

    if line_id:

        query = query.filter(
            Card.line_id == line_id
        )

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


# =====================================================
# JOB CHANGE CARD DETAILS
# =====================================================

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



# =====================================================
# DOWNLOAD CURRENT JOB CARD PDF FOR A PRODUCTION LINE
# =====================================================

@app.route("/line/<int:line_id>/pdf")
@auth
def download_line_pdf(line_id):

    line = db.session.get(Line, line_id)

    if not line or line.name not in PLANT_LINES:
        return "Production line not found", 404

    if not line.active_card_id:
        flash(f"No current Job Change Card available for Line {line.name}.", "warning")
        return redirect(url_for("dashboard"))

    card = db.session.get(Card, line.active_card_id)

    if not card:
        flash(f"No current Job Change Card available for Line {line.name}.", "warning")
        return redirect(url_for("dashboard"))

    buffer = BytesIO()
    styles = getSampleStyleSheet()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    elements = [
        Paragraph("HALDYN GLASS LIMITED", styles["Title"]),
        Paragraph("PRODUCTION JOB CHANGE CARD", styles["Heading2"]),
        Spacer(1, 14)
    ]

    rows = [
        ["Card Number", card.card_no],
        ["Production Line", f"Line {line.name}"],
        ["Job / Bottle Name", card.job_name],
        ["Job ON Date", str(card.job_on or "-")],
        ["Job OFF Date", str(card.job_off or "-")],
        ["Status", card.status],
        ["Created By", card.created_by],
        ["Created At", str(card.created_at or "-")],
    ]

    for key, label in FIELDS:
        value = (card.params or {}).get(key, "")
        if value not in (None, ""):
            rows.append([label, str(value)])

    table = Table(rows, colWidths=[175, 345], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E8EEF5")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#172B4D")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#AAB7C4")),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    elements.append(table)
    doc.build(elements)
    buffer.seek(0)

    safe_card_no = card.card_no.replace("/", "-").replace(" ", "_")
    filename = f"Haldyn_Job_Change_Line_{line.name}_{safe_card_no}.pdf"

    return send_file(
        buffer,
        as_attachment=True,
        download_name=filename,
        mimetype="application/pdf"
    )


# =====================================================
# DATABASE INITIALIZATION
# =====================================================

with app.app_context():

    db.create_all()

    # Ensure all required Haldyn production lines exist

    for line_name in PLANT_LINES:

        existing_line = Line.query.filter_by(
            name=line_name
        ).first()

        if not existing_line:

            db.session.add(
                Line(name=line_name)
            )

    db.session.commit()


# =====================================================
# RUN APPLICATION
# =====================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
