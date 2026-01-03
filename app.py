# All imports
from flask import Flask, request, render_template
import sqlite3
from datetime import date
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = Flask(__name__)

# Helper functions and routes
def get_db():
    return sqlite3.connect("db.sqlite3")

def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

# --- All your routes here ---
@app.route("/meter_update/<token>", methods=["GET", "POST"])
def meter_update(token):
    if request.method == "POST":
        eb_number = request.form["eb_number"]
        current = int(request.form["current"])

        db = get_db()
        cur = db.cursor()

        cur.execute(
            "SELECT current FROM meter_readings WHERE eb_number=? ORDER BY id DESC LIMIT 1",
            (eb_number,)
        )
        row = cur.fetchone()
        previous = row[0] if row else 0

        cur.execute(
            "INSERT INTO meter_readings VALUES (NULL, ?, ?, ?, ?)",
            (eb_number, previous, current, date.today())
        )

        units = current - previous
        amount = units * 5  # Rs.5 per unit

        cur.execute(
            "INSERT INTO bills VALUES (NULL, ?, ?, ?, ?)",
            (eb_number, amount, "2025-01-10", "UNPAID")
        )

        db.commit()
        return "Meter Reading Updated Successfully"

    return render_template("employee.html")# ... your code ...

@app.route("/view_bill", methods=["GET", "POST"])
def view_bill():
    bill = None
    if request.method == "POST":
        eb_number = request.form["eb_number"]
        conn = sqlite3.connect("db.sqlite3")
        conn.row_factory = dict_factory
        cur = conn.cursor()

        # Get latest meter reading
        cur.execute("""
            SELECT mr.eb_number, mr.previous, mr.current, 
                   (mr.current - mr.previous) as units,
                   b.amount, b.due_date, b.status
            FROM meter_readings mr
            JOIN bills b ON mr.eb_number = b.eb_number
            WHERE mr.eb_number=? ORDER BY mr.id DESC LIMIT 1
        """, (eb_number,))

        bill = cur.fetchone()
        conn.close()

    return render_template("user_bill.html", bill=bill)# ... your code ...

@app.route("/pay/<eb_number>")
def pay_bill(eb_number):
    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()
    cur.execute("UPDATE bills SET status='PAID' WHERE eb_number=?", (eb_number,))
    conn.commit()
    conn.close()
    return "Payment Successful"

def send_email(to_email, subject, body):
    sender_email = "bgopikrishnan2004@gmail.com"
    sender_password = "Harish_gopi_49"  # Use Gmail App Password

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = to_email
    msg['Subject'] = subject

    msg.attach(MIMEText(body, 'plain'))

    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login(sender_email, sender_password)
    text = msg.as_string()
    server.sendmail(sender_email, to_email, text)
    server.quit()

@app.route("/send_due_alerts")
def send_due_alerts():
    import datetime

    today = datetime.date.today()

    # Connect to the database
    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()

    # Select all unpaid bills with user info
    cur.execute("""
        SELECT u.name, u.email, b.eb_number, b.amount, b.due_date
        FROM bills b
        JOIN users u ON b.eb_number = u.eb_number
        WHERE b.status = 'UNPAID'
    """)
    unpaid_bills = cur.fetchall()
    conn.close()

    alerts_sent = 0

    for name, email, eb_number, amount, due_date in unpaid_bills:
        due_date_obj = datetime.datetime.strptime(due_date, "%Y-%m-%d").date()
        days_remaining = (due_date_obj - today).days

        # Send alert if due date is within next 3 days
        if 0 <= days_remaining <= 3:
            subject = "EB Bill Payment Reminder"
            body = f"Hello {name},\n\nYour EB bill of ₹{amount} for EB number {eb_number} is due on {due_date}.\nPlease pay on time to avoid shutdown or late fees.\n\nThank you."
            
            # Send email
            send_email(email, subject, body)
            alerts_sent += 1

    return f"✅ Payment reminders sent to {alerts_sent} users."



@app.route("/add_user", methods=["GET", "POST"])
def add_user():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        eb_number = request.form["eb_number"]
        area = request.form["area"]

        conn = sqlite3.connect("db.sqlite3")
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO users (name, email, phone, eb_number, area)
            VALUES (?, ?, ?, ?, ?)
        """, (name, email, phone, eb_number, area))
        conn.commit()
        conn.close()

        return "✅ User added successfully!"

    return render_template("add_user.html")

@app.route("/")
def home():
    return render_template("home.html")


@app.route("/shutdown_update", methods=["GET", "POST"])
def shutdown_update():
    if request.method == "POST":
        area = request.form["area"]
        start_date = request.form["start_date"]
        end_date = request.form["end_date"]
        description = request.form["description"]

        conn = sqlite3.connect("db.sqlite3")
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO shutdowns (area, start_date, end_date, description)
            VALUES (?, ?, ?, ?)
        """, (area, start_date, end_date, description))
        conn.commit()
        conn.close()

        return "✅ Shutdown schedule updated successfully"

    return render_template("shutdown_update.html")# ... your code ...

@app.route("/send_shutdown_alerts")
def send_shutdown_alerts():
    import datetime

    today = datetime.date.today()

    # Connect to the database
    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()

    # Get all scheduled shutdowns
    cur.execute("""
        SELECT area, start_date, end_date, description
        FROM shutdowns
    """)
    shutdowns = cur.fetchall()

    # Get all users
    cur.execute("""
        SELECT name, email, area
        FROM users
    """)
    users = cur.fetchall()

    conn.close()

    alerts_sent = 0

    # Match users with shutdown area
    for shutdown_area, start_date, end_date, description in shutdowns:
        start_obj = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
        end_obj = datetime.datetime.strptime(end_date, "%Y-%m-%d").date()

        # Only send alert if shutdown hasn't started yet
        if today <= start_obj:
            for name, email, user_area in users:
                if user_area == shutdown_area:
                    # Prepare email
                    subject = f"Scheduled Power Shutdown in {shutdown_area}"
                    body = f"Hello {name},\n\nPower shutdown in your area ({shutdown_area}) is scheduled from {start_date} to {end_date}.\nReason: {description}\n\nPlease plan accordingly."
                    
                    # Send email
                    send_email(email, subject, body)
                    alerts_sent += 1

    return f"✅ Shutdown alerts sent to {alerts_sent} users."


# --- RUN APP at the very end ---
if __name__ == "__main__":
    app.run(debug=True)
