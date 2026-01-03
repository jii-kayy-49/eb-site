from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import date, timedelta
import smtplib
from email.mime.text import MIMEText

app = Flask(__name__)
app.secret_key = "secret123"

def db():
    return sqlite3.connect("db.sqlite3")

# ---------------- EMAIL ----------------
def send_email(to, subject, body):
    sender = "bgopikrishnan2004@gmail.com"
    password = "Harish_gopi_49"
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(sender, password)
    server.send_message(msg)
    server.quit()

# ---------------- LOGIN ----------------
@app.route("/", methods=["GET","POST"])
def login():
    if request.method=="POST":
        user = request.form["username"]
        pwd = request.form["password"]
        role = request.form["role"]

        conn=db();cur=conn.cursor()
        if role=="admin":
            cur.execute("SELECT * FROM admins WHERE username=? AND password=?", (user,pwd))
            if cur.fetchone():
                session["admin"]=True
                return redirect("/admin")
        else:
            cur.execute("SELECT * FROM users WHERE eb_number=? AND password=?", (user,pwd))
            u=cur.fetchone()
            if u:
                session["eb"]=user
                return redirect("/user")
        return "Invalid Login"
    return render_template("login.html")

# ---------------- ADMIN DASHBOARD ----------------
@app.route("/admin")
def admin():
    if "admin" not in session:
        return redirect("/")
    return render_template("admin_dashboard.html")

# ---------------- USER DASHBOARD ----------------
@app.route("/user")
def user():
    if "eb" not in session:
        return redirect("/")
    return render_template("user_dashboard.html")

# ---------------- ADD USER ----------------
@app.route("/add_user", methods=["GET","POST"])
def add_user():
    if request.method=="POST":
        conn=db();cur=conn.cursor()
        cur.execute("""
        INSERT INTO users VALUES(NULL,?,?,?,?,?,?)
        """,(request.form["name"],request.form["email"],request.form["phone"],
             request.form["eb"],request.form["area"],request.form["password"]))
        conn.commit();conn.close()
        return "User Added"
    return render_template("add_user.html")

# ---------------- METER UPDATE ----------------
@app.route("/meter_update", methods=["GET","POST"])
def meter_update():
    if request.method=="POST":
        eb=request.form["eb"]
        current=int(request.form["current"])
        conn=db();cur=conn.cursor()
        cur.execute("SELECT current FROM meter_readings WHERE eb_number=? ORDER BY id DESC LIMIT 1",(eb,))
        r=cur.fetchone()
        previous=r[0] if r else 0
        cur.execute("INSERT INTO meter_readings VALUES(NULL,?,?,?,?)",(eb,previous,current,date.today()))
        units=current-previous
        amount=units*5
        due=date.today()+timedelta(days=30)
        cur.execute("INSERT INTO bills VALUES(NULL,?,?,?,?)",(eb,amount,due,"UNPAID"))
        conn.commit();conn.close()
        return "Meter Updated"
    return render_template("meter_update.html")

# ---------------- VIEW BILL ----------------
@app.route("/view_bill")
def view_bill():
    eb=session["eb"]
    conn=db();conn.row_factory=sqlite3.Row;cur=conn.cursor()
    cur.execute("SELECT * FROM bills WHERE eb_number=? ORDER BY id DESC LIMIT 1",(eb,))
    bill=cur.fetchone()
    conn.close()
    return render_template("view_bill.html",bill=bill)

# ---------------- PAY BILL ----------------
@app.route("/pay")
def pay():
    eb=session["eb"]
    conn=db();cur=conn.cursor()
    cur.execute("UPDATE bills SET status='PAID' WHERE eb_number=?",(eb,))
    conn.commit();conn.close()
    return render_template("pay_bill.html")

# ---------------- SHUTDOWN ----------------
@app.route("/shutdown", methods=["GET","POST"])
def shutdown():
    if request.method=="POST":
        conn=db();cur=conn.cursor()
        cur.execute("INSERT INTO shutdowns VALUES(NULL,?,?,?,?)",
        (request.form["area"],request.form["start"],request.form["end"],request.form["desc"]))
        conn.commit();conn.close()
        return "Shutdown Added"
    return render_template("shutdown_update.html")

# ---------------- ALERTS ----------------
@app.route("/send_alerts")
def alerts():
    today=date.today()
    conn=db();cur=conn.cursor()
    cur.execute("""
    SELECT u.email,b.amount,b.due_date
    FROM bills b JOIN users u ON b.eb_number=u.eb_number
    WHERE b.status='UNPAID'
    """)
    for e,a,d in cur.fetchall():
        if (date.fromisoformat(d)-today).days<=3:
            send_email(e,"EB Bill Due",f"Bill ₹{a} due on {d}")
    return "Alerts Sent"

if __name__=="__main__":
    app.run(debug=True)
