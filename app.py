import hmac
import os
import secrets
import uuid
from urllib.parse import urlparse

from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from flask_login import (
    LoginManager,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from werkzeug.utils import secure_filename

from models import (
    AdminUser,
    ContactMessage,
    Project,
    db,
    get_setting,
    seed_initial_data,
    set_setting,
)

load_dotenv()


# ==============================================================================
# PERSONAL PROFILE DATA (Edit your details, links, skills & resume info here)
# ==============================================================================
PORTFOLIO_PROFILE = {
    # Basic info & social links
    "name": "Purushothaman K",
    "initials": "PK",
    "role": "Artificial Intelligence & Data Science Student | Full-Stack Developer & Cloud/ML Enthusiast",
    "location": "Kanchipuram, Tamil Nadu, India",
    "phone": "9360670263",
    "email": "purushothpurushothaman47@gmail.com",
    "linkedin": "https://linkedin.com/in/purushothaman70",
    "github": "https://github.com/purushothaman451",

    # About / Professional Summary
    "summary": (
        "Results-oriented Artificial Intelligence & Data Science student with proven "
        "expertise in full-stack web development and machine learning deployment. "
        "Demonstrated success in leading cross-functional hackathon teams and architecting "
        "end-to-end applications, from high-accuracy computer vision models to scalable "
        "competitive coding platforms. Adept at leveraging Python, JavaScript, and "
        "algorithmic problem-solving to optimize system performance and deliver impactful, "
        "data-driven software solutions."
    ),

    # Categorized Technical Skills
    "skills": [
        {
            "category": "Programming Languages",
            "icon": "code",
            "items": ["Python", "Java", "C", "JavaScript"],
        },
        {
            "category": "Web Technologies & Frameworks",
            "icon": "layers",
            "items": ["HTML5", "CSS3", "Flask", "Tailwind CSS", "Bootstrap", "Jinja2"],
        },
        {
            "category": "Databases & Data Management",
            "icon": "database",
            "items": ["SQL", "Supabase", "SQLAlchemy", "SQLite", "Data Modeling"],
        },
        {
            "category": "Tools & Core Concepts",
            "icon": "cpu",
            "items": [
                "Machine Learning",
                "Computer Vision",
                "Data Structures & Algorithms",
                "Git/GitHub",
                "Vercel",
                "AWS",
                "VS CODE",
            ],
        },
    ],

    # Work & Internship Experience
    "experience": [
        {
            "role": "Full-Stack Development & AI Integration Intern",
            "organization": "Book Buddy Organization",
            "mode": "Remote",
            "period": "May 2025 – Aug 2025",
            "highlights": [
                (
                    "Architected and deployed end-to-end web applications utilizing HTML5, "
                    "CSS3, JavaScript, and Flask to build scalable RESTful APIs and robust "
                    "backend logic."
                ),
                (
                    "Managed version control pipelines and collaborative release cycles "
                    "utilizing Git and GitHub, configuring complex remote origin pathways to "
                    "ensure seamless continuous integration and live staging via Vercel."
                ),
            ],
        }
    ],

    # Education History
    "education": [
        {
            "degree": "B.Tech in Artificial Intelligence & Data Science",
            "institution": "Adhi College of Engineering and Technology, Kanchipuram",
            "metric": "CGPA: 8.62",
            "period": "Expected Graduation: 2026",
        },
        {
            "degree": "Higher Secondary Certificate (12th Standard)",
            "institution": "Pachaiyappa's Higher Secondary School, Kanchipuram",
            "metric": "79%",
            "period": "Completed",
        },
    ],

    # Achievements & Certifications
    "achievements": [
        {
            "title": "83+ DSA Problems Solved on LeetCode",
            "detail": "Consistent algorithmic problem-solving across arrays, trees, graphs, and dynamic programming.",
            "badge": "Competitive Coding",
        },
        {
            "title": "Oracle Cloud Infrastructure (OCI) AI Certified",
            "detail": "Earned via Naan Mudhalvan program covering cloud AI services and applied machine learning.",
            "badge": "Cloud & AI",
        },
        {
            "title": "Oracle Cloud Infrastructure (OCI) Certified",
            "detail": "Validated foundational cloud architecture, networking, and deployment knowledge.",
            "badge": "Cloud",
        },
        {
            "title": "Typewriting Junior Grade Certified",
            "detail": "Certified proficiency in high-speed, accurate keyboarding and documentation.",
            "badge": "Certification",
        },
    ],

    # Spoken Languages
    "languages": [
        {"name": "Tamil", "proficiency": "Fluent"},
        {"name": "English", "proficiency": "Fluent"},
        {"name": "Telugu", "proficiency": "Native"},
    ],
}


# ==============================================================================
# FLASK & VERCEL CONFIGURATION
# ==============================================================================
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Use /tmp on Vercel because /var/task is read-only
IS_VERCEL = not os.access(BASE_DIR, os.W_OK)
UPLOAD_FOLDER = "/tmp/uploads" if IS_VERCEL else os.path.join(BASE_DIR, "static", "uploads")
DEFAULT_DB_PATH = "/tmp/portfolio.db" if IS_VERCEL else os.path.join(BASE_DIR, "portfolio.db")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

database_url = os.environ.get("DATABASE_URL")
if database_url and database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app = Flask(__name__, instance_path="/tmp" if IS_VERCEL else None)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
app.config["SQLALCHEMY_DATABASE_URI"] = database_url or f"sqlite:///{DEFAULT_DB_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB upload cap
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = "admin_login"
login_manager.login_message = "Please sign in to access the Admin Dashboard."
login_manager.login_message_category = "warning"
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    expected_username = os.environ.get("ADMIN_USERNAME", "admin")
    if user_id and hmac.compare_digest(user_id, expected_username):
        return AdminUser(expected_username)
    return None


with app.app_context():
    db.create_all()
    seed_initial_data()


# ==============================================================================
# SIMPLE HELPERS (CSRF, Image Uploads, URL Validation)
# ==============================================================================
def get_csrf_token():
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(32)
    return session["_csrf_token"]


app.jinja_env.globals["csrf_token"] = get_csrf_token


def check_csrf():
    session_token = session.get("_csrf_token")
    form_token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    if not session_token or not form_token:
        abort(400, description="Missing security token. Please refresh and try again.")
    if not hmac.compare_digest(str(session_token), str(form_token)):
        abort(400, description="Invalid security token. Please refresh and try again.")


def is_valid_image(file_storage):
    filename = file_storage.filename or ""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False

    # Verify magic bytes so non-images renamed to .png/.jpg are rejected
    header = file_storage.stream.read(16)
    file_storage.stream.seek(0)
    is_png = header.startswith(b"\x89PNG\r\n\x1a\n")
    is_jpg = header.startswith(b"\xff\xd8\xff")
    is_webp = len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    return is_png or is_jpg or is_webp


def save_uploaded_image(file_storage, prefix="project"):
    if not file_storage or not file_storage.filename:
        return None
    if not is_valid_image(file_storage):
        raise ValueError("Please upload a valid PNG, JPG, JPEG, or WEBP image.")

    clean_name = secure_filename(file_storage.filename) or "image.png"
    unique_name = f"{prefix}_{uuid.uuid4().hex[:10]}_{clean_name}"
    upload_dir = app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    file_storage.save(os.path.join(upload_dir, unique_name))
    return unique_name


def delete_uploaded_image(filename):
    # Only delete user-uploaded files, never built-in default SVGs under img/
    if not filename or filename.startswith("img/"):
        return
    upload_dir = os.path.abspath(app.config["UPLOAD_FOLDER"])
    file_path = os.path.abspath(os.path.join(upload_dir, os.path.basename(filename)))
    if file_path.startswith(upload_dir + os.sep) and os.path.isfile(file_path):
        os.remove(file_path)


def clean_optional_url(raw_url):
    if not raw_url or not raw_url.strip():
        return None, None
    url = raw_url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None, "URLs must start with http:// or https:// and include a valid domain."
    return url, None


def get_profile_image_path():
    saved = get_setting("profile_image", "img/profile-avatar.svg")
    if saved and not saved.startswith("img/"):
        return f"uploads/{saved}", True
    return saved or "img/profile-avatar.svg", False


# ==============================================================================
# PUBLIC ROUTES
# ==============================================================================
@app.route("/static/uploads/<path:filename>")
def uploaded_file(filename):
    # On Vercel, check /tmp/uploads first for runtime uploads before static/uploads
    if IS_VERCEL and os.path.isfile(os.path.join(app.config["UPLOAD_FOLDER"], filename)):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)
    return send_from_directory(os.path.join(BASE_DIR, "static", "uploads"), filename)


@app.errorhandler(413)
def file_too_large(_error):
    flash("Uploaded image exceeds the 5 MB size limit.", "error")
    return redirect(request.referrer or url_for("admin_dashboard"))


@app.route("/")
def index():
    projects = Project.query.order_by(Project.display_order.asc(), Project.created_at.desc()).all()
    profile_image_path, _ = get_profile_image_path()

    # Build unique tech filter buttons from existing projects
    filter_tags = []
    seen = set()
    for project in projects:
        for tag in project.tech_list:
            if tag.lower() not in seen:
                seen.add(tag.lower())
                filter_tags.append(tag)

    return render_template(
        "index.html",
        profile=PORTFOLIO_PROFILE,
        projects=projects,
        filter_tags=filter_tags[:10],
        profile_image_path=profile_image_path,
    )


@app.route("/contact", methods=["POST"])
def submit_contact():
    check_csrf()
    is_ajax = request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest"
    data = request.get_json(silent=True) if request.is_json else request.form

    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    subject = (data.get("subject") or "").strip()
    message = (data.get("message") or "").strip()

    error = None
    if len(name) < 2:
        error = "Please enter your full name (at least 2 characters)."
    elif "@" not in email or "." not in email.split("@")[-1]:
        error = "Please enter a valid email address."
    elif len(message) < 10:
        error = "Please enter a message of at least 10 characters."

    if error:
        if is_ajax:
            return jsonify({"ok": False, "error": error}), 400
        flash(error, "error")
        return redirect(url_for("index") + "#contact")

    db.session.add(
        ContactMessage(
            name=name[:120],
            email=email[:150],
            subject=subject[:200] if subject else "Portfolio Inquiry",
            message=message[:2000],
        )
    )
    db.session.commit()

    success_msg = "Thank you! Your message has been received."
    if is_ajax:
        return jsonify({"ok": True, "message": success_msg}), 201
    flash(success_msg, "success")
    return redirect(url_for("index") + "#contact")


# ==============================================================================
# ADMIN AUTHENTICATION ROUTES
# ==============================================================================
@app.route("/admin")
def admin_root():
    if current_user.is_authenticated:
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("admin_login"))


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated:
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        check_csrf()
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        expected_user = os.environ.get("ADMIN_USERNAME", "admin")
        expected_pass = os.environ.get("ADMIN_PASSWORD", "admin123")

        if hmac.compare_digest(username, expected_user) and hmac.compare_digest(
            password, expected_pass
        ):
            login_user(AdminUser(expected_user), remember=True)
            flash("Welcome back! Signed in to Admin Dashboard.", "success")

            # Only redirect to local paths after login
            next_url = request.args.get("next")
            if next_url:
                parsed_next = urlparse(next_url)
                parsed_host = urlparse(request.host_url)
                if not parsed_next.netloc or parsed_next.netloc == parsed_host.netloc:
                    return redirect(next_url)
            return redirect(url_for("admin_dashboard"))

        flash("Invalid username or password. Please try again.", "error")

    return render_template("login.html", profile=PORTFOLIO_PROFILE)


@app.route("/admin/logout", methods=["POST"])
@login_required
def admin_logout():
    check_csrf()
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("admin_login"))


# ==============================================================================
# ADMIN DASHBOARD & CRUD ROUTES
# ==============================================================================
@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    projects = Project.query.order_by(Project.display_order.asc(), Project.created_at.desc()).all()
    messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    profile_image_path, has_custom_photo = get_profile_image_path()

    stats = {
        "total_projects": len(projects),
        "live_links": sum(1 for p in projects if p.live_url),
        "github_links": sum(1 for p in projects if p.github_url),
        "messages_count": len(messages),
    }

    return render_template(
        "dashboard.html",
        profile=PORTFOLIO_PROFILE,
        projects=projects,
        messages=messages,
        stats=stats,
        profile_image_path=profile_image_path,
        has_custom_profile_photo=has_custom_photo,
    )


@app.route("/admin/project/add", methods=["POST"])
@login_required
def add_project():
    check_csrf()

    title = (request.form.get("title") or "").strip()
    subtitle = (request.form.get("subtitle") or "").strip() or None
    tech_stack = (request.form.get("tech_stack") or "").strip()
    description = (request.form.get("description") or "").strip()

    if not title or not tech_stack or not description:
        flash("Title, Tech Stack, and Description are required.", "error")
        return redirect(url_for("admin_dashboard"))

    live_url, live_err = clean_optional_url(request.form.get("live_url"))
    if live_err:
        flash(f"Live Demo URL error: {live_err}", "error")
        return redirect(url_for("admin_dashboard"))

    github_url, gh_err = clean_optional_url(request.form.get("github_url"))
    if gh_err:
        flash(f"GitHub URL error: {gh_err}", "error")
        return redirect(url_for("admin_dashboard"))

    image_filename = None
    image_file = request.files.get("image")
    if image_file and image_file.filename:
        try:
            image_filename = save_uploaded_image(image_file, prefix="project")
        except ValueError as err:
            flash(str(err), "error")
            return redirect(url_for("admin_dashboard"))

    max_order = db.session.query(db.func.max(Project.display_order)).scalar() or 0
    project = Project(
        title=title[:150],
        subtitle=subtitle[:200] if subtitle else None,
        tech_stack=tech_stack[:300],
        description=description,
        live_url=live_url,
        github_url=github_url,
        image_filename=image_filename,
        display_order=max_order + 1,
    )
    db.session.add(project)
    db.session.commit()

    flash(f'Project "{project.title}" has been added.', "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/project/edit/<int:project_id>", methods=["GET", "POST"])
@login_required
def edit_project(project_id):
    project = db.session.get(Project, project_id)
    if not project:
        abort(404)

    if request.method == "POST":
        check_csrf()

        title = (request.form.get("title") or "").strip()
        subtitle = (request.form.get("subtitle") or "").strip() or None
        tech_stack = (request.form.get("tech_stack") or "").strip()
        description = (request.form.get("description") or "").strip()
        remove_image = request.form.get("remove_image") == "on"

        if not title or not tech_stack or not description:
            flash("Title, Tech Stack, and Description are required.", "error")
            return render_template("edit_project.html", project=project, profile=PORTFOLIO_PROFILE)

        live_url, live_err = clean_optional_url(request.form.get("live_url"))
        if live_err:
            flash(f"Live Demo URL error: {live_err}", "error")
            return render_template("edit_project.html", project=project, profile=PORTFOLIO_PROFILE)

        github_url, gh_err = clean_optional_url(request.form.get("github_url"))
        if gh_err:
            flash(f"GitHub URL error: {gh_err}", "error")
            return render_template("edit_project.html", project=project, profile=PORTFOLIO_PROFILE)

        image_file = request.files.get("image")
        if image_file and image_file.filename:
            try:
                new_filename = save_uploaded_image(image_file, prefix="project")
            except ValueError as err:
                flash(str(err), "error")
                return render_template("edit_project.html", project=project, profile=PORTFOLIO_PROFILE)
            delete_uploaded_image(project.image_filename)
            project.image_filename = new_filename
        elif remove_image:
            delete_uploaded_image(project.image_filename)
            project.image_filename = None

        project.title = title[:150]
        project.subtitle = subtitle[:200] if subtitle else None
        project.tech_stack = tech_stack[:300]
        project.description = description
        project.live_url = live_url
        project.github_url = github_url

        db.session.commit()
        flash(f'Project "{project.title}" updated successfully.', "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("edit_project.html", project=project, profile=PORTFOLIO_PROFILE)


@app.route("/admin/project/delete/<int:project_id>", methods=["POST"])
@login_required
def delete_project(project_id):
    check_csrf()
    project = db.session.get(Project, project_id)
    if not project:
        abort(404)

    title = project.title
    delete_uploaded_image(project.image_filename)
    db.session.delete(project)
    db.session.commit()

    flash(f'Project "{title}" deleted successfully.', "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/profile-photo", methods=["POST"])
@login_required
def update_profile_photo():
    check_csrf()
    action = request.form.get("action", "upload")
    current_photo = get_setting("profile_image", "img/profile-avatar.svg")

    if action == "reset":
        delete_uploaded_image(current_photo)
        set_setting("profile_image", "img/profile-avatar.svg")
        flash("Profile photo reset to default avatar.", "info")
        return redirect(url_for("admin_dashboard"))

    photo_file = request.files.get("profile_photo")
    if not photo_file or not photo_file.filename:
        flash("Please choose an image file to upload.", "error")
        return redirect(url_for("admin_dashboard"))

    try:
        new_filename = save_uploaded_image(photo_file, prefix="profile")
    except ValueError as err:
        flash(str(err), "error")
        return redirect(url_for("admin_dashboard"))

    delete_uploaded_image(current_photo)
    set_setting("profile_image", new_filename)
    flash("Profile photo updated successfully.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/message/delete/<int:message_id>", methods=["POST"])
@login_required
def delete_message(message_id):
    check_csrf()
    msg = db.session.get(ContactMessage, message_id)
    if not msg:
        abort(404)
    db.session.delete(msg)
    db.session.commit()
    flash("Message deleted.", "info")
    return redirect(url_for("admin_dashboard"))


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_ENV") == "development", host="127.0.0.1", port=5000)
