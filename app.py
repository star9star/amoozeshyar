from flask import Flask, render_template, request, redirect, url_for, session, flash
from functools import wraps
import os

from database import (
    init_db, add_user, verify_user, add_course, assign_course, get_all_teachers,
    get_all_students, get_all_courses, teacher_add_grade,
    get_teacher_courses, get_grades_by_course,
    register_course_for_student, get_available_courses_with_teachers,
    get_student_selected_courses, get_student_transcript,
    get_students_registered_for_teacher_course, generate_course_code,
    get_assigned_courses, get_teacher_grades
)

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev_secret_key")

init_db()

def role_required(role):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if session.get('role') != role:
                flash("⚠️ دسترسی نامعتبر.")
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return wrapped
    return decorator

@app.route('/', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        user = verify_user(username, password)
        if user:
            session['username'] = user['username']
            session['role'] = user['role']
            session['code'] = user.get('code')
            if user['role'] == 'employee':
                return redirect(url_for('dashboard_employee'))
            elif user['role'] == 'teacher':
                return redirect(url_for('dashboard_teacher'))
            elif user['role'] == 'student':
                return redirect(url_for('dashboard_student'))
        else:
            error = "❌ نام کاربری یا رمز عبور اشتباه است."
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard_employee')
@role_required('employee')
def dashboard_employee():
    return render_template('dashboard_employee.html', username=session.get('username'))

@app.route('/register_teacher', methods=['GET', 'POST'])
@role_required('employee')
def register_teacher():
    message = error = None
    teachers = get_all_teachers()
    if request.method == 'POST':
        firstname = request.form.get('firstname', '').strip()
        lastname = request.form.get('lastname', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not all([firstname, lastname, username, password]):
            error = "⚠️ تمام فیلدها الزامی هستند."
        else:
            res = add_user(username, password, 'teacher', firstname, lastname)
            if res == 'exists':
                error = "❌ این نام کاربری از قبل وجود دارد."
            else:
                message = "✅ استاد با موفقیت ثبت شد."
                teachers = get_all_teachers()
    return render_template('register_teacher.html', teachers=teachers, message=message, error=error)

@app.route('/register_student', methods=['GET', 'POST'])
@role_required('employee')
def register_student():
    message = error = None
    students = get_all_students()
    if request.method == 'POST':
        firstname = request.form.get('firstname', '').strip()
        lastname = request.form.get('lastname', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not all([firstname, lastname, username, password]):
            error = "⚠️ تمام فیلدها الزامی هستند."
        else:
            res = add_user(username, password, 'student', firstname, lastname)
            if res == 'exists':
                error = "❌ این نام کاربری از قبل وجود دارد."
            else:
                message = "✅ دانشجو با موفقیت ثبت شد."
                students = get_all_students()
    return render_template('register_student.html', students=students, message=message, error=error)

@app.route('/register_course', methods=['GET', 'POST'])
@role_required('employee')
def register_course():
    if request.method == 'POST':
        code = request.form.get('code', '').strip() or None
        name = request.form.get('name', '').strip()
        units = request.form.get('units', '').strip()  # ✅ fixed key name

        if not all([name, units]):
            flash('⚠️ تمام فیلدها الزامی هستند.')
        else:
            res = add_course(code, name, units)
            if res == 'exists':
                flash('❌ این کد درس قبلاً ثبت شده است.')
            elif res == 'invalid_units':
                flash('⚠️ واحد درس باید بین ۱ تا ۴ باشد.')
            else:
                flash('✅ درس با موفقیت ثبت شد.')

    return render_template('register_course.html', courses=get_all_courses())

@app.route('/view_courses')
@role_required('employee')
def view_courses():
    courses = get_all_courses()
    return render_template('view_courses.html', courses=courses)

@app.route('/assign_course', methods=['GET', 'POST'])
@role_required('employee')
def assign_course_page():
    message = None
    teachers = get_all_teachers()
    courses = get_all_courses()
    assignments = get_assigned_courses()

    if request.method == 'POST':
        teacher_code = request.form.get('teacher_code')
        course_code = request.form.get('course_code')

        if not all([teacher_code, course_code]):
            message = "⚠️ لطفاً استاد و درس را انتخاب کنید."
        else:
            res = assign_course(teacher_code, course_code)
            if res == 'exists':
                message = "❌ این تخصیص از قبل وجود دارد."
            else:
                message = "✅ تخصیص انجام شد."
                assignments = get_assigned_courses()

    return render_template('assign_course.html', teachers=teachers, courses=courses, assignments=assignments, message=message)

@app.route('/dashboard_teacher')
@role_required('teacher')
def dashboard_teacher():
    return render_template('dashboard_teacher.html', username=session.get('username'))

@app.route('/add_grade', methods=['GET', 'POST'])
@role_required('teacher')
def add_grade_page():
    teacher_code = session.get('code')
    message = None
    students_for_course = []
    courses = get_teacher_courses(teacher_code)

    selected_course = request.form.get('course_code') if request.method == 'POST' else None

    if selected_course:
        students_for_course = get_students_registered_for_teacher_course(teacher_code, selected_course)

    if request.method == 'POST' and 'grade' in request.form:
        student_code = request.form.get('student_code')
        grade = request.form.get('grade')
        if student_code and selected_course and grade:
            res = teacher_add_grade(teacher_code, student_code, selected_course, grade)

            message = "✅ نمره ثبت شد." if res == "success" else "⚠️ خطا در ثبت نمره."

    return render_template('add_grade.html', courses=courses, students=students_for_course, message=message)

@app.route('/view_grades', methods=['GET', 'POST'])
@role_required('teacher')
def view_grades():
    teacher_code = session.get('code')
    courses = get_teacher_courses(teacher_code)
    students = []
    selected_course = None
    top_student = None

    if request.method == 'POST':
        selected_course = request.form.get('course_code')
        if selected_course:
            students = get_grades_by_course(selected_course)
            if students:
                top_student = students[0]
    return render_template('view_grades.html', courses=courses, students=students, selected_course=selected_course, top_student=top_student)

@app.route('/dashboard_student')
@role_required('student')
def dashboard_student():
    return render_template('dashboard_student.html', username=session.get('username'))

@app.route('/register_units', methods=['GET', 'POST'])
@role_required('student')
def register_units():
    student_code = session.get('code')
    message = None
    show_back = True
    selected = get_student_selected_courses(student_code)

    courses = get_available_courses_with_teachers()

    if request.method == 'POST':
        combined_value = request.form.get('course_code_teacher')
        if not combined_value:
            message = "⚠️ لطفاً درس را انتخاب کنید."
        else:
            course_code, teacher_code = combined_value.split('|')
            res = register_course_for_student(student_code, course_code, teacher_code)
            if res == "exists":
                message = "⚠️ این درس را قبلاً انتخاب کرده‌اید."
            elif res == "teacher_not_assigned":
                message = "⚠️ این درس به این استاد تخصیص داده نشده است."
            else:
                message = "✅ درس با موفقیت انتخاب شد."
            selected = get_student_selected_courses(student_code)


    return render_template('register_units.html', message=message, courses=courses, selected=selected, show_back=show_back)

@app.route('/view_transcript')
@role_required('student')
def view_transcript():
    student_code = session.get('code')
    transcript = get_student_transcript(student_code)
    grades = [float(t['grade']) for t in transcript if t['grade'] is not None]
    avg = round(sum(grades) / len(grades), 2) if grades else None
    return render_template('view_transcript.html', transcript=transcript, avg=avg, show_back=True)

if __name__ == '__main__':
    app.run(debug=True)
