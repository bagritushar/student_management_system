from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3
import pandas as pd
import os

# PDF
from reportlab.pdfgen import canvas

app = Flask(__name__)
app.secret_key = "secret123"

# Upload Folder
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Create Upload Folder
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Database Connection
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

# Create Table
def create_table():

    conn = get_db()

    conn.execute('''
    CREATE TABLE IF NOT EXISTS students (

        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        age TEXT,
        course TEXT,
        subject TEXT,
        marks INTEGER,
        photo TEXT

    )
    ''')

    conn.commit()
    conn.close()

create_table()

# Grade Logic
def get_grade(marks):

    if marks >= 80:
        return "A"

    elif marks >= 60:
        return "B"

    elif marks >= 40:
        return "C"

    else:
        return "Fail"

# Remark Logic
def get_remark(marks):

    if marks >= 80:
        return "Excellent"

    elif marks >= 60:
        return "Good"

    elif marks >= 40:
        return "Average"

    else:
        return "Poor"

# Login
# Login
@app.route("/", methods=["GET", "POST"])
def login():

    error = None

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "123":

            session["user"] = username
            return redirect("/dashboard")

        else:

            error = "Invalid Username or Password"

    return render_template("login.html", error=error)

# Dashboard
@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect("/")

    search = request.args.get("search")
    course = request.args.get("course")

    conn = get_db()

    query = "SELECT * FROM students WHERE 1=1"
    params = []

    if search:
        query += " AND name LIKE ?"
        params.append('%' + search + '%')

    if course:
        query += " AND course LIKE ?"
        params.append('%' + course + '%')

    students = conn.execute(query, params).fetchall()

    # Sort Students
    students = sorted(students, key=lambda x: x["marks"], reverse=True)

    # Analytics
    total_students = len(students)

    if total_students > 0:

        avg_marks = sum([s["marks"] for s in students]) // total_students

        highest_marks = max([s["marks"] for s in students])

        topper = students[0]["name"]

    else:

        avg_marks = 0
        highest_marks = 0
        topper = "No Data"

    pass_count = len([s for s in students if s["marks"] >= 40])

    fail_count = len([s for s in students if s["marks"] < 40])

    conn.close()

    return render_template(

        "dashboard.html",

        students=students,

        get_grade=get_grade,
        get_remark=get_remark,

        total_students=total_students,
        avg_marks=avg_marks,
        highest_marks=highest_marks,

        pass_count=pass_count,
        fail_count=fail_count,

        topper=topper

    )

# Add Student
@app.route("/add", methods=["GET", "POST"])
def add_student():

    if "user" not in session:
        return redirect("/")

    if request.method == "POST":

        name = request.form["name"]
        age = request.form["age"]
        course = request.form["course"]
        subject = request.form["subject"]
        marks = int(request.form["marks"])

        # Photo
        photo = request.files["photo"]

        filename = photo.filename

        photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        conn = get_db()

        conn.execute(

            "INSERT INTO students (name, age, course, subject, marks, photo) VALUES (?, ?, ?, ?, ?, ?)",

            (name, age, course, subject, marks, filename)

        )

        conn.commit()
        conn.close()

        return redirect("/dashboard")

    return render_template("add_student.html")

# Delete
@app.route("/delete/<int:id>")
def delete_student(id):

    if "user" not in session:
        return redirect("/")

    conn = get_db()

    conn.execute("DELETE FROM students WHERE id=?", (id,))

    conn.commit()
    conn.close()

    return redirect("/dashboard")

# Edit
@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_student(id):

    if "user" not in session:
        return redirect("/")

    conn = get_db()

    if request.method == "POST":

        name = request.form["name"]
        age = request.form["age"]
        course = request.form["course"]
        subject = request.form["subject"]
        marks = int(request.form["marks"])

        photo = request.files["photo"]

        if photo.filename != "":

            filename = photo.filename

            photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

            conn.execute(

                "UPDATE students SET name=?, age=?, course=?, subject=?, marks=?, photo=? WHERE id=?",

                (name, age, course, subject, marks, filename, id)

            )

        else:

            conn.execute(

                "UPDATE students SET name=?, age=?, course=?, subject=?, marks=? WHERE id=?",

                (name, age, course, subject, marks, id)

            )

        conn.commit()
        conn.close()

        return redirect("/dashboard")

    student = conn.execute(

        "SELECT * FROM students WHERE id=?",
        (id,)

    ).fetchone()

    conn.close()

    return render_template("edit_student.html", student=student)

# Export Excel
@app.route("/export")
def export():

    if "user" not in session:
        return redirect("/")

    conn = get_db()

    data = conn.execute("SELECT * FROM students").fetchall()

    conn.close()

    df = pd.DataFrame(

        data,

        columns=["ID", "Name", "Age", "Course", "Subject", "Marks", "Photo"]

    )

    file_path = "students.xlsx"

    df.to_excel(file_path, index=False)

    return send_file(file_path, as_attachment=True)
# Digital Result Card
@app.route("/result/<int:id>")
def result(id):

    if "user" not in session:
        return redirect("/")

    conn = get_db()

    student = conn.execute(

        "SELECT * FROM students WHERE id=?",
        (id,)

    ).fetchone()

    conn.close()

    return render_template(

        "result.html",

        student=student,

        get_grade=get_grade,
        get_remark=get_remark

    )
# PDF Result Export
@app.route("/pdf/<int:id>")
def pdf(id):

    if "user" not in session:
        return redirect("/")

    conn = get_db()

    student = conn.execute(

        "SELECT * FROM students WHERE id=?",
        (id,)

    ).fetchone()

    conn.close()

    file_name = f"{student['name']}_result.pdf"

    c = canvas.Canvas(file_name)

    # Heading
    c.setFont("Helvetica-Bold", 22)
    c.drawString(180, 800, "Student Result Card")

    # Student Data
    c.setFont("Helvetica", 14)

    c.drawString(80, 720, f"Name : {student['name']}")
    c.drawString(80, 690, f"Age : {student['age']}")
    c.drawString(80, 660, f"Course : {student['course']}")
    c.drawString(80, 630, f"Subject : {student['subject']}")
    c.drawString(80, 600, f"Marks : {student['marks']}/100")

    # Grade
    grade = get_grade(student['marks'])

    c.drawString(80, 570, f"Grade : {grade}")

    # Remark
    remark = get_remark(student['marks'])

    c.drawString(80, 540, f"Remark : {remark}")

    # Status
    status = "PASS" if student['marks'] >= 40 else "FAIL"

    c.drawString(80, 510, f"Status : {status}")

    # Footer
    c.setFont("Helvetica-Bold", 16)

    c.drawString(180, 430, "Advanced Student Result System")

    c.save()

    return send_file(file_name, as_attachment=True)

# Logout
@app.route("/logout")
def logout():

    session.pop("user", None)

    return redirect("/")

# Run App
if __name__ == "__main__":
    app.run(debug=True)