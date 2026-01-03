from flask import Flask, request, render_template
import sqlite3
from datetime import date

app = Flask(__name__)

def get_db():
    return sqlite3.connect("db.sqlite3")

@app.route("/meter_update/<token>", methods=["GET", "POST"])
def meter_update(token):
    

if __name__ == "__main__":
    app.run(debug=True)


def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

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

    return render_template("user_bill.html", bill=bill)

@app.route("/pay/<eb_number>")
def pay_bill(eb_number):
    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()
    cur.execute("UPDATE bills SET status='PAID' WHERE eb_number=?", (eb_number,))
    conn.commit()
    conn.close()
    return "Payment Successful"


import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_email(to_email, subject, body):
    sender_email = "your_email@gmail.com"
    sender_password = "your_app_password"  # Use Gmail App Password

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

    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()

    # Select unpaid bills
    cur.execute("""
        SELECT u.name, u.email, b.eb_number, b.amount, b.due_date
        FROM bills b
        JOIN users u ON b.eb_number = u.eb_number
        WHERE b.status='UNPAID'
    """)

    rows = cur.fetchall()
    conn.close()

    for name, email, eb_number, amount, due_date in rows:
        due_date_obj = datetime.datetime.strptime(due_date, "%Y-%m-%d").date()
        if (due_date_obj - today).days <= 3:  # Alert 3 days before due date
            subject = "EB Bill Payment Reminder"
            body = f"Hello {name},\nYour EB bill of ₹{amount} for EB number {eb_number} is due on {due_date}.\nPlease pay on time to avoid shutdown."
            send_email(email, subject, body)

    return "✅ Due alerts sent!"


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

    return render_template("shutdown_update.html")

@app.route("/send_shutdown_alerts")
def send_shutdown_alerts():
    import datetime
    today = datetime.date.today()

    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()

    # Get all active shutdowns
    cur.execute("""
        SELECT area, start_date, end_date, description
        FROM shutdowns
    """)
    shutdowns = cur.fetchall()

    # Get all users
    cur.execute("SELECT name, email, phone FROM users")
    users = cur.fetchall()
    conn.close()

    for name, email, phone in users:
        for area, start_date, end_date, description in shutdowns:
            start_obj = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
            end_obj = datetime.datetime.strptime(end_date, "%Y-%m-%d").date()

            if today <= start_obj:  # Send alert if shutdown is upcoming
                subject = f"Scheduled Power Shutdown in {area}"
                body = f"Hello {name},\nPower shutdown in your area ({area}) is scheduled from {start_date} to {end_date}.\nDetails: {description}"
                send_email(email, subject, body)

    return "✅ Shutdown alerts sent!"



# Route to add new user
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


# Route to update meter reading
@app.route("/meter_update/<token>", methods=["GET", "POST"])
def meter_update(token):
    # Use your existing meter_update code
    return render_template("employee.html")


# Route to view bill
@app.route("/view_bill", methods=["GET", "POST"])
def view_bill():
    # Use your existing view_bill code
    return render_template("user_bill.html", bill=bill)


# Route to schedule shutdown
@app.route("/shutdown_update", methods=["GET", "POST"])
def shutdown_update():
    # Use your existing shutdown_update code
    return render_template("shutdown_update.html")
