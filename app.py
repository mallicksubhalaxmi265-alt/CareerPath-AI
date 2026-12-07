import re
import pytesseract
import fitz
from PIL import Image
import os

from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from db import get_db_connection

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


app = Flask(__name__)

print("Current project folder:", os.getcwd())
print("Template folder:", app.template_folder)

app.secret_key = "careerpath-ai-secret-key"


# ==========================================
# UPLOAD SETTINGS
# ==========================================

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"pdf"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


# ==========================================
# SKILLS LIST
# ==========================================

SKILLS = [
    "Python", "Java", "C", "C++", "JavaScript",
    "HTML", "CSS", "React", "Flask", "FastAPI",
    "SQL", "MySQL", "MongoDB", "Excel",
    "Power BI", "Tableau", "Pandas", "NumPy",
    "Matplotlib", "Machine Learning", "Data Analysis",
    "Git", "GitHub", "Tesseract OCR"
]


# ==========================================
# FLEXIBLE RESUME SKILL DETECTION
# ==========================================

def extract_skills_from_resume(resume_text):

    detected_skills = []

    text = resume_text.lower()

    skill_aliases = {
        "python": ["python", "python3"],
        "java": ["java"],
        "c": ["c"],
        "c++": ["c++"],
        "javascript": ["javascript", "java script", "js"],
        "html": ["html", "html5", "htmls"],
        "css": ["css", "css3"],
        "react": ["react", "reactjs", "react.js"],
        "flask": ["flask"],
        "fastapi": ["fastapi", "fast api"],
        "sql": ["sql", "structured query language"],
        "mysql": ["mysql", "my sql"],
        "mongodb": ["mongodb", "mongo db"],
        "excel": ["excel", "ms excel", "microsoft excel"],
        "power bi": ["power bi", "powerbi"],
        "tableau": ["tableau"],
        "pandas": ["pandas"],
        "numpy": ["numpy"],
        "matplotlib": ["matplotlib"],
        "machine learning": ["machine learning", "ml"],
        "data analysis": ["data analysis", "data analytics"],
        "git": ["git"],
        "github": ["github", "git hub"],
        "tesseract ocr": ["tesseract ocr", "tesseract"]
    }

    # Recognize different skill-section headings
    skill_heading = re.compile(
        r"^\s*(?:"
        r"technical\s+skills|"
        r"skills|"
        r"key\s+skills|"
        r"core\s+skills|"
        r"professional\s+skills|"
        r"programming\s+languages|"
        r"technical\s+expertise|"
        r"technical\s+proficiency|"
        r"technologies|"
        r"tools\s*(?:and|&)\s*technologies|"
        r"tools\s*(?:and|&)\s*skills|"
        r"core\s+competencies|"
        r"areas\s+of\s+expertise|"
        r"skill\s+set|"
        r"technology\s+stack|"
        r"it\s+skills"
        r")\s*:?\s*(.*)$",
        re.IGNORECASE
    )

    # Recognize where the skills section ends
    end_heading = re.compile(
        r"^\s*(?:"
        r"education|"
        r"academic\s+qualification|"
        r"key\s+projects|"
        r"projects|"
        r"work\s+experience|"
        r"professional\s+experience|"
        r"experience|"
        r"internships?|"
        r"certifications?(?:\s*(?:&|and)\s*training)?|"
        r"achievements|"
        r"personal\s+details|"
        r"languages\s+known|"
        r"interests|"
        r"hobbies|"
        r"references"
        r")\s*:?\s*$",
        re.IGNORECASE
    )

    lines = text.splitlines()

    skills_section = []
    heading_found = False

    # Find the skills section
    for line in lines:

        line = line.strip()

        if not heading_found:

            match = skill_heading.match(line)

            if match:

                heading_found = True

                remaining_text = match.group(1).strip()

                if remaining_text:
                    skills_section.append(remaining_text)

                continue

        else:

            if end_heading.match(line):
                break

            skills_section.append(line)

    # If no skills heading is found,
    # search the complete resume
    if heading_found:
        search_text = " ".join(skills_section)
    else:
        search_text = text

    # Correct common OCR mistakes
    search_text = re.sub(r"\bhtmls\b", "html", search_text)
    search_text = re.sub(r"\bcsss?\b", "css", search_text)

    # Detect skills using complete-word matching
    for skill in SKILLS:

        canonical = skill.lower()

        aliases = skill_aliases.get(
            canonical,
            [canonical]
        )

        for alias in aliases:

            pattern = (
                r"(?<![a-z0-9])"
                + re.escape(alias.lower())
                + r"(?![a-z0-9])"
            )

            if re.search(pattern, search_text):

                detected_skills.append(skill)
                break

    return detected_skills


# ==========================================
# CHECK PDF FILE
# ==========================================

def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# ==========================================
# HOME
# ==========================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================
# REGISTER
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        password_hash = generate_password_hash(password)

        try:

            connection = get_db_connection()
            cursor = connection.cursor()

            query = """
                INSERT INTO users
                (name, email, password_hash)
                VALUES (%s, %s, %s)
            """

            cursor.execute(
                query,
                (name, email, password_hash)
            )

            connection.commit()

            cursor.close()
            connection.close()

            return "Registration successful!"

        except Exception as e:

            return f"Registration failed: {e}"

    return render_template("register.html")


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        try:

            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                "SELECT * FROM users WHERE email = %s",
                (email,)
            )

            user = cursor.fetchone()

            cursor.close()
            connection.close()

            if user and check_password_hash(
                user["password_hash"],
                password
            ):

                if user["status"] == "Blocked":
                    return "Your account has been blocked by the administrator!"

                session["user_id"] = user["id"]
                session["user_name"] = user["name"]
                session["role"] = user["role"]

                if user["role"] == "admin":
                    return redirect(url_for("admin_dashboard"))

                return redirect(url_for("dashboard"))

            return "Invalid email or password!"

        except Exception as e:

            return f"Login failed: {e}"

    return render_template("login.html")


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/dashboard")
def dashboard():

    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            COUNT(CASE WHEN status != 'Saved' THEN 1 END) AS total_applied,
            COUNT(CASE WHEN status = 'Under Review' THEN 1 END) AS under_review,
            COUNT(CASE WHEN status = 'Interview Scheduled' THEN 1 END) AS interviews,
            COUNT(CASE WHEN status = 'Selected' THEN 1 END) AS selected,
            COUNT(CASE WHEN status = 'Rejected' THEN 1 END) AS rejected
        FROM applications
        WHERE user_id = %s
    """, (user_id,))

    stats = cursor.fetchone()

    cursor.execute("""
        SELECT
            jobs.role,
            jobs.company,
            applications.status,
            applications.applied_at
        FROM applications
        JOIN jobs ON applications.job_id = jobs.id
        WHERE applications.user_id = %s
        AND applications.status != 'Saved'
        ORDER BY applications.applied_at DESC
        LIMIT 5
    """, (user_id,))

    recent_applications = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "dashboard.html",
        stats=stats,
        recent_applications=recent_applications
    )


# ==========================================
# RESUME UPLOAD AND ANALYSIS
# ==========================================

@app.route("/resume", methods=["GET", "POST"])
def resume():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        file = request.files.get("resume")

        if not file or file.filename == "":
            return "Please select a resume."

        if not allowed_file(file.filename):
            return "Only PDF files are allowed."

        user_id = session["user_id"]

        filename = secure_filename(file.filename)
        filename = f"user_{user_id}_{filename}"

        os.makedirs(
            app.config["UPLOAD_FOLDER"],
            exist_ok=True
        )

        filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            filename
        )

        file.save(filepath)

        # Extract text from uploaded PDF
        doc = fitz.open(filepath)

        resume_text = ""

        try:

            for page in doc:

                pix = page.get_pixmap(
                    matrix=fitz.Matrix(2, 2)
                )

                img = Image.frombytes(
                    "RGB",
                    [pix.width, pix.height],
                    pix.samples
                )

                resume_text += (
                    pytesseract.image_to_string(img) + "\n"
                )

        finally:

            doc.close()

        print("=========== RESUME TEXT ===========")
        print(resume_text)
        print("===================================")

        # Detect skills from the extracted resume text
        detected_skills = extract_skills_from_resume(resume_text)

        print("========== RESUME SKILL ANALYSIS ==========")
        print("DETECTED SKILLS:", detected_skills)
        print("TOTAL SKILLS:", len(detected_skills))
        print("===========================================")

        # Save detected skills in MySQL
        connection = get_db_connection()
        cursor = connection.cursor()

        try:

            cursor.execute(
                "DELETE FROM user_skills WHERE user_id = %s",
                (user_id,)
            )

            for skill in detected_skills:

                cursor.execute(
                    """
                    INSERT INTO user_skills (user_id, skill)
                    VALUES (%s, %s)
                    """,
                    (user_id, skill)
                )

            connection.commit()

        except Exception:

            connection.rollback()
            raise

        finally:

            cursor.close()
            connection.close()

        print("Resume skills saved successfully!")

        return render_template(
            "resume_result.html",
            skills=detected_skills
        )

    return render_template("resume.html")


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))


# ==========================================
# ALL JOBS
# ==========================================

@app.route("/jobs")
def jobs():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM jobs")
    jobs = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("jobs.html", jobs=jobs)


# ==========================================
# JOB MATCHING
# ==========================================

@app.route("/job_matches")
def job_matches():

    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT skill FROM user_skills WHERE user_id = %s",
        (user_id,)
    )

    user_skills_rows = cursor.fetchall()

    user_skill_list = [
        row["skill"].lower().strip()
        for row in user_skills_rows
    ]

    cursor.execute("SELECT * FROM jobs")
    jobs = cursor.fetchall()

    cursor.execute(
    """
    SELECT job_id
    FROM applications
    WHERE user_id = %s AND status != 'Saved'
    """,
    (user_id,)
)

    applied_job_rows = cursor.fetchall()

    applied_job_ids = [
        row["job_id"] for row in applied_job_rows
    ]

    cursor.close()
    connection.close()

    matched_jobs = []

    for job in jobs:

        required_skills = [
            skill.strip().lower()
            for skill in job["required_skills"].split(",")
            if skill.strip()
        ]

        matched_skills = [
            skill
            for skill in required_skills
            if skill in user_skill_list
        ]

        missing_skills = [
            skill
            for skill in required_skills
            if skill not in user_skill_list
        ]

        if required_skills:

            match_percentage = round(
                (len(matched_skills) / len(required_skills)) * 100
            )

        else:

            match_percentage = 0

        matched_jobs.append({
            "id": job["id"],
            "role": job["role"],
            "company": job["company"],
            "location": job["location"],
            "job_type": job["job_type"],
            "description": job["description"],
            "required_skills": required_skills,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "match_percentage": match_percentage,
            "already_applied": job["id"] in applied_job_ids
        })

    matched_jobs.sort(
        key=lambda x: x["match_percentage"],
        reverse=True
    )

    return render_template(
        "job_matches.html",
        jobs=matched_jobs,
        user_skills=user_skill_list
    )


# ==========================================
# JOB DETAILS
# ==========================================

@app.route("/job/<int:job_id>")
def job_details(job_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM jobs WHERE id = %s",
        (job_id,)
    )

    job = cursor.fetchone()

    cursor.close()
    connection.close()

    if not job:
        return "Job not found", 404

    return render_template(
        "job_details.html",
        job=job
    )


# ==========================================
# SAVE JOB
# ==========================================

@app.route("/save_job/<int:job_id>")
def save_job(job_id):

    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(buffered=True)

    cursor.execute("""
        SELECT id, status
        FROM applications
        WHERE user_id = %s AND job_id = %s
    """, (user_id, job_id))

    existing_job = cursor.fetchone()

    if not existing_job:

        cursor.execute("""
            INSERT INTO applications (user_id, job_id, status)
            VALUES (%s, %s, 'Saved')
        """, (user_id, job_id))

        connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("job_details", job_id=job_id))


# ==========================================
# SAVED JOBS
# ==========================================

@app.route("/saved_jobs")
def saved_jobs():

    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            jobs.*,
            applications.id AS application_id,
            applications.status
        FROM applications
        JOIN jobs ON applications.job_id = jobs.id
        WHERE applications.user_id = %s
        AND applications.status = 'Saved'
    """, (user_id,))

    saved_jobs = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "saved_jobs.html",
        saved_jobs=saved_jobs
    )


# ==========================================
# APPLY FOR JOB
# ==========================================

@app.route("/apply_job/<int:job_id>")
def apply_job(job_id):

    user_id = session.get("user_id")

    print("CURRENT LOGGED-IN USER ID:", user_id)

    if not user_id:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(buffered=True)

    try:

        cursor.execute("""
            SELECT id, status
            FROM applications
            WHERE user_id = %s AND job_id = %s
        """, (user_id, job_id))

        existing_application = cursor.fetchone()

        if existing_application:

            application_id = existing_application[0]
            current_status = existing_application[1]

            if current_status == "Saved":

                cursor.execute("""
                    UPDATE applications
                    SET status = 'Applied'
                    WHERE id = %s
                """, (application_id,))

                connection.commit()

        else:

            cursor.execute("""
                INSERT INTO applications
                (user_id, job_id, status)
                VALUES (%s, %s, 'Applied')
            """, (user_id, job_id))

            connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        cursor.close()
        connection.close()

    return redirect(url_for("job_details", job_id=job_id))


# ==========================================
# APPLIED JOBS
# ==========================================

@app.route("/applied_jobs")
def applied_jobs():

    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True, buffered=True)

    cursor.execute("""
        SELECT
            jobs.*,
            applications.id AS application_id,
            applications.applied_at,
            applications.status
        FROM applications
        JOIN jobs ON applications.job_id = jobs.id
        WHERE applications.user_id = %s
        AND applications.status != 'Saved'
        ORDER BY applications.applied_at DESC
    """, (user_id,))

    applied_jobs = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "applied_jobs.html",
        applied_jobs=applied_jobs
    )


# ==========================================
# REMOVE SAVED JOB
# ==========================================

@app.route("/remove_saved_job/<int:application_id>")
def remove_saved_job(application_id):

    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM applications
        WHERE id = %s
        AND user_id = %s
        AND status = 'Saved'
    """, (application_id, user_id))

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("saved_jobs"))


# ==========================================
# ADMIN APPLICATION STATUS UPDATE
# ==========================================

@app.route(
    "/update_application_status/<int:application_id>",
    methods=["POST"]
)
def admin_update_application_status(application_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return redirect(url_for("dashboard"))

    new_status = request.form.get("status")

    allowed_statuses = [
        "Applied",
        "Under Review",
        "Interview Scheduled",
        "Selected",
        "Rejected"
    ]

    if new_status not in allowed_statuses:
        return "Invalid application status", 400

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        UPDATE applications
        SET status = %s
        WHERE id = %s
        """,
        (new_status, application_id)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("admin_applications"))


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/admin_dashboard")
def admin_dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return redirect(url_for("dashboard"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total_jobs FROM jobs")
    total_jobs = cursor.fetchone()["total_jobs"]

    cursor.execute("SELECT COUNT(*) AS total_users FROM users")
    total_users = cursor.fetchone()["total_users"]

    cursor.execute(
        "SELECT COUNT(*) AS total_applications FROM applications"
    )
    total_applications = cursor.fetchone()["total_applications"]

    cursor.execute("""
        SELECT COUNT(*) AS selected_candidates
        FROM applications
        WHERE status = 'Selected'
    """)

    selected_candidates = cursor.fetchone()["selected_candidates"]

    cursor.execute("SELECT * FROM jobs ORDER BY id DESC")
    jobs = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "admin_dashboard.html",
        total_jobs=total_jobs,
        total_users=total_users,
        total_applications=total_applications,
        selected_candidates=selected_candidates,
        jobs=jobs
    )


# ==========================================
# CHANGE USER ROLE
# ==========================================

@app.route("/change_user_role/<int:user_id>", methods=["POST"])
def change_user_role(user_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return redirect(url_for("dashboard"))

    new_role = request.form.get("role")

    if new_role not in ["user", "admin"]:
        return "Invalid role", 400

    if user_id == session.get("user_id"):
        return "You cannot change your own role!"

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "UPDATE users SET role = %s WHERE id = %s",
        (new_role, user_id)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("admin_users"))


# ==========================================
# EDIT USER
# ==========================================

@app.route("/edit_user/<int:user_id>", methods=["GET", "POST"])
def edit_user(user_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return redirect(url_for("dashboard"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":

        name = request.form.get("name")
        email = request.form.get("email")

        cursor.execute("""
            UPDATE users
            SET name = %s, email = %s
            WHERE id = %s
        """, (name, email, user_id))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(url_for("admin_users"))

    cursor.execute(
        "SELECT id, name, email FROM users WHERE id = %s",
        (user_id,)
    )

    user = cursor.fetchone()

    cursor.close()
    connection.close()

    if not user:
        return "User not found", 404

    return render_template("edit_user.html", user=user)


# ==========================================
# DELETE USER
# ==========================================

@app.route("/delete_user/<int:user_id>", methods=["POST"])
def delete_user(user_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return redirect(url_for("dashboard"))

    if user_id == session.get("user_id"):
        return "You cannot delete your own account!"

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM users WHERE id = %s",
        (user_id,)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("admin_users"))


# ==========================================
# BLOCK / UNBLOCK USER
# ==========================================

@app.route("/toggle_user_status/<int:user_id>", methods=["POST"])
def toggle_user_status(user_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return redirect(url_for("dashboard"))

    if user_id == session.get("user_id"):
        return "You cannot block your own account!"

    new_status = request.form.get("status")

    if new_status not in ["Active", "Blocked"]:
        return "Invalid status", 400

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "UPDATE users SET status = %s WHERE id = %s",
        (new_status, user_id)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("admin_users"))


# ==========================================
# ADD NEW JOB
# ==========================================

@app.route("/add_job", methods=["GET", "POST"])
def add_job():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        role = request.form.get("role")
        company = request.form.get("company")
        location = request.form.get("location")
        job_type = request.form.get("job_type")
        required_skills = request.form.get("required_skills")

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO jobs
            (role, company, location, job_type, required_skills)
            VALUES (%s, %s, %s, %s, %s)
        """, (role, company, location, job_type, required_skills))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(url_for("admin_dashboard"))

    return render_template("add_job.html")


# ==========================================
# EDIT JOB
# ==========================================

@app.route("/edit_job/<int:job_id>", methods=["GET", "POST"])
def edit_job(job_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return redirect(url_for("dashboard"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":

        role = request.form.get("role")
        company = request.form.get("company")
        location = request.form.get("location")
        job_type = request.form.get("job_type")
        required_skills = request.form.get("required_skills")

        cursor.execute("""
            UPDATE jobs
            SET role = %s,
                company = %s,
                location = %s,
                job_type = %s,
                required_skills = %s
            WHERE id = %s
        """, (role, company, location, job_type, required_skills, job_id))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(url_for("admin_dashboard"))

    cursor.execute(
        "SELECT * FROM jobs WHERE id = %s",
        (job_id,)
    )

    job = cursor.fetchone()

    cursor.close()
    connection.close()

    if not job:
        return "Job not found", 404

    return render_template("edit_job.html", job=job)


# ==========================================
# DELETE JOB
# ==========================================

@app.route("/delete_job/<int:job_id>")
def delete_job(job_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return redirect(url_for("dashboard"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM jobs WHERE id = %s",
        (job_id,)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(url_for("admin_dashboard"))


# ==========================================
# ADMIN USER MANAGEMENT
# ==========================================

@app.route("/admin_users")
def admin_users():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return redirect(url_for("dashboard"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT id, name, email, role, status
        FROM users
        ORDER BY id DESC
    """)

    users = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "admin_users.html",
        users=users
    )


# ==========================================
# ADMIN APPLICATION MANAGEMENT
# ==========================================

@app.route("/admin_applications")
def admin_applications():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return redirect(url_for("dashboard"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            applications.id,
            users.name,
            users.email,
            jobs.role,
            jobs.company,
            applications.status,
            applications.applied_at
        FROM applications
        JOIN users ON applications.user_id = users.id
        JOIN jobs ON applications.job_id = jobs.id
        ORDER BY applications.applied_at DESC
    """)

    applications = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "admin_applications.html",
        applications=applications
    )


# ==========================================
# RESUME RESULT PAGE
# ==========================================

@app.route("/resume_result")
def resume_result():

    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT skill FROM user_skills WHERE user_id = %s",
        (session["user_id"],)
    )

    skills = [row[0] for row in cursor.fetchall()]

    cursor.close()
    connection.close()

    return render_template(
        "resume_result.html",
        skills=skills
    )


# ==========================================
# RUN FLASK APPLICATION
# ==========================================

if __name__ == "__main__":

    print(app.url_map)

    print(
        "APPLIED JOBS ROUTE:",
        app.view_functions.get("applied_jobs")
    )

    app.run(debug=True)