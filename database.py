import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash


def get_db_connection():
    conn = sqlite3.connect("users.db")
    conn.row_factory = sqlite3.Row
    return conn



def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    # جدول کاربران (همه نقش‌ها)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        code TEXT PRIMARY KEY,
        firstname TEXT NOT NULL,
        lastname TEXT NOT NULL,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS courses (
        code TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        units INTEGER CHECK(units BETWEEN 1 AND 4)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS assignments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        teacher_code TEXT,
        course_code TEXT,
        FOREIGN KEY (teacher_code) REFERENCES users(code),
        FOREIGN KEY (course_code) REFERENCES courses(code),
        UNIQUE(teacher_code, course_code)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS student_courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_code TEXT,
        course_code TEXT,
        teacher_code TEXT,
        FOREIGN KEY (student_code) REFERENCES users(code),
        FOREIGN KEY (course_code) REFERENCES courses(code),
        FOREIGN KEY (teacher_code) REFERENCES users(code),
        UNIQUE(student_code, course_code, teacher_code)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS grades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_code TEXT,
        course_code TEXT,
        teacher_code TEXT,
        grade REAL CHECK(grade BETWEEN 0 AND 20),
        FOREIGN KEY (student_code) REFERENCES users(code),
        FOREIGN KEY (course_code) REFERENCES courses(code),
        FOREIGN KEY (teacher_code) REFERENCES users(code),
        UNIQUE(student_code, course_code, teacher_code)
    )
    """)

    cur.execute("SELECT * FROM users WHERE role='employee'")
    if not cur.fetchone():
        cur.execute("""
            INSERT INTO users (code, firstname, lastname, username, password, role)
            VALUES (?, ?, ?, ?, ?, ?)
        """, ("EMP001", "ادمین", "سیستم", "admin", generate_password_hash("1234"), "employee"))

    conn.commit()
    conn.close()



def generate_code(role):
    prefix = {"teacher": "T", "student": "S", "employee": "E"}.get(role, "U")
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users WHERE role=?", (role,))
    count = cur.fetchone()[0] + 1
    conn.close()
    return f"{prefix}{count:03d}"


def generate_course_code():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM courses")
    count = cur.fetchone()[0] + 1
    conn.close()
    return f"C{count:03d}"



def add_user(username, password, role, firstname, lastname):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM users WHERE username=?", (username,))
    if cur.fetchone():
        conn.close()
        return "exists"

    code = generate_code(role)
    try:
        cur.execute("""
            INSERT INTO users (code, firstname, lastname, username, password, role)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (code, firstname, lastname, username, generate_password_hash(password), role))
        conn.commit()
        conn.close()
        return "success"
    except sqlite3.IntegrityError:
        conn.close()
        return "exists"



def verify_user(username, password):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username=?", (username,))
    user = cur.fetchone()
    conn.close()
    if user and check_password_hash(user["password"], password):
        return dict(user)
    return None


def get_all_teachers():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE role='teacher'")
    rows = cur.fetchall()
    conn.close()
    return rows


def get_all_students():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE role='student'")
    rows = cur.fetchall()
    conn.close()
    return rows



def add_course(code, name, units):
    try:
        units = int(units)
    except ValueError:
        return "invalid_units"
    if not (1 <= units <= 4):
        return "invalid_units"
    if not code:
        code = generate_course_code()

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM courses WHERE code=?", (code,))
    if cur.fetchone():
        conn.close()
        return "exists"
    cur.execute("INSERT INTO courses (code, name, units) VALUES (?, ?, ?)", (code, name, units))
    conn.commit()
    conn.close()
    return "success"


def get_all_courses():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM courses")
    rows = cur.fetchall()
    conn.close()
    return rows



def assign_course(teacher_code, course_code):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM assignments WHERE teacher_code=? AND course_code=?", (teacher_code, course_code))
    if cur.fetchone():
        conn.close()
        return "exists"
    cur.execute("INSERT INTO assignments (teacher_code, course_code) VALUES (?, ?)", (teacher_code, course_code))
    conn.commit()
    conn.close()
    return "success"


def get_assigned_courses():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT 
            a.teacher_code,
            t.firstname || ' ' || t.lastname AS teacher_name,
            a.course_code,
            c.name AS course_name
        FROM assignments a
        JOIN users t ON a.teacher_code = t.code
        JOIN courses c ON a.course_code = c.code
        ORDER BY a.teacher_code
    """)
    data = cur.fetchall()
    conn.close()
    return data




def get_available_courses_with_teachers():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT 
            c.code AS course_code,
            c.name AS course_name,
            c.units,
            u.code AS teacher_code,
            u.firstname AS teacher_firstname,
            u.lastname AS teacher_lastname
        FROM assignments a
        JOIN courses c ON a.course_code = c.code
        JOIN users u ON a.teacher_code = u.code
    """)
    rows = cur.fetchall()
    conn.close()
    return rows



def register_course_for_student(student_code, course_code, teacher_code):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT 1 FROM assignments WHERE teacher_code=? AND course_code=?", (teacher_code, course_code))
    if not cur.fetchone():
        conn.close()
        return "teacher_not_assigned"

    cur.execute("""
        SELECT 1 FROM student_courses
        WHERE student_code=? AND course_code=? AND teacher_code=?
    """, (student_code, course_code, teacher_code))
    if cur.fetchone():
        conn.close()
        return "exists"

    cur.execute("""
        INSERT INTO student_courses (student_code, course_code, teacher_code)
        VALUES (?, ?, ?)
    """, (student_code, course_code, teacher_code))
    conn.commit()
    conn.close()
    return "success"


def get_student_selected_courses(student_code):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT c.code, c.name, c.units, u.firstname, u.lastname
        FROM student_courses sc
        JOIN courses c ON sc.course_code = c.code
        JOIN users u ON sc.teacher_code = u.code
        WHERE sc.student_code = ?
    """, (student_code,))
    rows = cur.fetchall()
    conn.close()
    return rows


def get_students_registered_for_teacher_course(teacher_code, course_code):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT u.code, u.firstname, u.lastname
        FROM student_courses sc
        JOIN users u ON sc.student_code = u.code
        WHERE sc.teacher_code=? AND sc.course_code=?
    """, (teacher_code, course_code))
    rows = cur.fetchall()
    conn.close()
    return rows



def teacher_add_grade(teacher_code, student_code, course_code, grade):
    try:
        grade = float(grade)
    except ValueError:
        return "invalid_grade"
    if not (0 <= grade <= 20):
        return "invalid_grade"

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM assignments WHERE teacher_code=? AND course_code=?", (teacher_code, course_code))
    if not cur.fetchone():
        conn.close()
        return "not_assigned"

    cur.execute("""
        SELECT 1 FROM student_courses WHERE student_code=? AND course_code=? AND teacher_code=?
    """, (student_code, course_code, teacher_code))
    if not cur.fetchone():
        conn.close()
        return "student_not_registered"

    cur.execute("""
        INSERT OR REPLACE INTO grades (student_code, course_code, teacher_code, grade)
        VALUES (?, ?, ?, ?)
    """, (student_code, course_code, teacher_code, grade))
    conn.commit()
    conn.close()
    return "success"


def get_teacher_courses(teacher_code):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT c.code, c.name, c.units
        FROM assignments a
        JOIN courses c ON a.course_code = c.code
        WHERE a.teacher_code=?
    """, (teacher_code,))
    rows = cur.fetchall()
    conn.close()
    return rows


def get_grades_by_course(course_code):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT g.student_code, u.firstname, u.lastname, g.grade
        FROM grades g
        JOIN users u ON g.student_code = u.code
        WHERE g.course_code=?
        ORDER BY g.grade DESC
    """, (course_code,))
    rows = cur.fetchall()
    conn.close()
    return rows


def get_student_transcript(student_code):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT c.name AS course_name, c.units, g.grade, u.firstname AS teacher_firstname, u.lastname AS teacher_lastname
        FROM grades g
        JOIN courses c ON g.course_code = c.code
        JOIN users u ON g.teacher_code = u.code
        WHERE g.student_code=?
    """, (student_code,))
    rows = cur.fetchall()
    conn.close()
    return rows
def get_teacher_grades(teacher_code):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT g.student_code, u.firstname, u.lastname, c.name AS course_name, g.grade
        FROM grades g
        JOIN users u ON g.student_code = u.code
        JOIN courses c ON g.course_code = c.code
        WHERE g.teacher_code=?
        ORDER BY c.name
    """, (teacher_code,))
    rows = cur.fetchall()
    conn.close()
    return rows
