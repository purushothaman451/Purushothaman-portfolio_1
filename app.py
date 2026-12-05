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

IS_VERCEL = os.environ.get("VERCEL") == "1"
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = (
    "/tmp/uploads" if IS_VERCEL else os.path.join(BASE_DIR, "static", "uploads")
)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

PORTFOLIO_PROFILE = {
    "name": "Purushothaman K",
    "initials": "PK",
    "role": "Artificial Intelligence & Data Science Student | Full-Stack Developer & Cloud/ML Enthusiast",
    "location": "Kanchipuram, Tamil Nadu, India",
    "phone": "9360670263",
    "email": "purushothpurushothaman47@gmail.com",
    "linkedin": "https://linkedin.com/in/purushothaman70",
    "github": "https://github.com/purushothaman451",
    "summary": (
        "Results-oriented Artificial Intelligence & Data Science student with proven "
        "expertise in full-stack web development and machine learning deployment. "
        "Demonstrated success in leading cross-functional hackathon teams and architecting "
        "end-to-end applications, from high-accuracy computer vision models to scalable "
        "competitive coding platforms. Adept at leveraging Python, JavaScript, and "
        "algorithmic problem-solving to optimize system performance and deliver impactful, "
        "data-driven software solutions."
    ),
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
                "VS CODE"
            ],
        },
    ],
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
    "languages": [
        {"name": "Tamil", "proficiency": "Fluent"},
        {"name": "English", "proficiency": "Fluent"},
        {"name": "Telugu", "proficiency": "Native"},
    ],
}


def allowed_file(filename: str) -> bool:
    """Return True if filename has an allowed image extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def is_valid_image_bytes(stream) -> bool:
    """Inspect leading file bytes to verify PNG, JPEG, or WEBP signature."""
    header = stream.read(16)
    stream.seek(0)
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return True
    if header.startswith(b"\xff\xd8\xff"):
        return True
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return True
    return False


def save_uploaded_image(file_storage, prefix: str = "project") -> str | None:
    """Validate and store an uploaded image inside static/uploads/, returning its filename."""
    if not file_storage or not file_storage.filename:
        return None
    if not allowed_file(file_storage.filename):
        raise ValueError("Unsupported file type. Allowed formats: PNG, JPG, JPEG, WEBP.")
    if not is_valid_image_bytes(file_storage.stream):
        raise ValueError("Uploaded file content is not a valid PNG, JPG, or WEBP image.")

    safe_name = secure_filename(file_storage.filename)
    if not safe_name:
        safe_name = "image.png"
    unique_name = f"{prefix}_{uuid.uuid4().hex[:10]}_{safe_name}"
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    destination = os.path.join(UPLOAD_FOLDER, unique_name)
    file_storage.save(destination)
    return unique_name


def delete_uploaded_file(filename: str | None) -> None:
    """Delete a user-uploaded file from static/uploads/ safely."""
    if not filename or filename.startswith("img/"):
        return
    base_name = os.path.basename(filename)
    target_path = os.path.abspath(os.path.join(UPLOAD_FOLDER, base_name))
    uploads_abs = os.path.abspath(UPLOAD_FOLDER)
    if target_path.startswith(uploads_abs + os.sep) and os.path.isfile(target_path):
        os.remove(target_path)


def normalize_optional_url(raw_url: str | None) -> tuple[str | None, str | None]:
    """Validate optional http/https URL, returning (normalized_url, error_message)."""
    if not raw_url:
        return None, None
    cleaned = raw_url.strip()
    if not cleaned:
        return None, None
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None, "URLs must begin with http:// or https:// and include a valid domain."
    return cleaned, None


def is_safe_redirect_target(target: str | None) -> bool:
    """Ensure next redirect URL stays on the local origin."""
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(target)
    return (not test_url.netloc or test_url.netloc == ref_url.netloc) and test_url.scheme in (
        "",
        "http",
        "https",
    )


def get_csrf_token() -> str:
    """Generate or retrieve a per-session CSRF token."""
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(32)
    return session["_csrf_token"]


def validate_csrf_token() -> None:
    """Validate CSRF token on POST requests; abort with 400 on mismatch."""
    session_token = session.get("_csrf_token")
    submitted_token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    if not session_token or not submitted_token or not hmac.compare_digest(
        str(session_token), str(submitted_token)
    ):
        abort(400, description="Invalid or missing security token. Please refresh and try again.")


def create_app(test_config: dict | None = None) -> Flask:
    """Application factory for the Portfolio web application."""
    app = Flask(
        __name__,
        instance_path="/tmp" if IS_VERCEL else None,
    )

    default_db_path = (
        "/tmp/portfolio.db" if IS_VERCEL else os.path.join(BASE_DIR, "portfolio.db")
    )
    database_url = os.environ.get("DATABASE_URL")
    if database_url and database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production"),
        SQLALCHEMY_DATABASE_URI=database_url or f"sqlite:///{default_db_path}",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        UPLOAD_FOLDER=UPLOAD_FOLDER,
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = "admin_login"
    login_manager.login_message = "Please sign in to access the Admin Dashboard."
    login_manager.login_message_category = "warning"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id: str) -> AdminUser | None:
        expected_username = os.environ.get("ADMIN_USERNAME", "admin")
        if user_id and hmac.compare_digest(user_id, expected_username):
            return AdminUser(username=expected_username)
        return None

    app.jinja_env.globals["csrf_token"] = get_csrf_token

    with app.app_context():
        db.create_all()
        seed_initial_data()

    @app.route("/static/uploads/<path:filename>")
    def uploaded_file(filename: str):
        local_static_uploads = os.path.join(BASE_DIR, "static", "uploads")
        if IS_VERCEL and os.path.isfile(os.path.join(UPLOAD_FOLDER, filename)):
            return send_from_directory(UPLOAD_FOLDER, filename)
        return send_from_directory(local_static_uploads, filename)

    @app.errorhandler(413)
    def file_too_large(_error):
        flash("Uploaded image exceeds the 5 MB size limit.", "error")
        return redirect(request.referrer or url_for("admin_dashboard"))

    @app.route("/")
    def index():
        projects = Project.query.order_by(
            Project.display_order.asc(), Project.created_at.desc()
        ).all()
        profile_image_setting = get_setting("profile_image", "img/profile-avatar.svg")
        if profile_image_setting and not profile_image_setting.startswith("img/"):
            profile_image_path = f"uploads/{profile_image_setting}"
        else:
            profile_image_path = profile_image_setting or "img/profile-avatar.svg"

        # Collect distinct tech stack tags for interactive filtering
        unique_tags = []
        seen_lower = set()
        for project in projects:
            for tag in project.tech_list:
                key = tag.lower()
                if key not in seen_lower:
                    seen_lower.add(key)
                    unique_tags.append(tag)

        return render_template(
            "index.html",
            profile=PORTFOLIO_PROFILE,
            projects=projects,
            filter_tags=unique_tags[:10],
            profile_image_path=profile_image_path,
        )

    @app.route("/contact", methods=["POST"])
    def submit_contact():
        validate_csrf_token()
        is_json = request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest"
        payload = request.get_json(silent=True) if request.is_json else request.form

        name = (payload.get("name") or "").strip()
        email = (payload.get("email") or "").strip()
        subject = (payload.get("subject") or "").strip()
        message = (payload.get("message") or "").strip()

        if len(name) < 2:
            msg = "Please enter your full name (at least 2 characters)."
            return (jsonify({"ok": False, "error": msg}), 400) if is_json else (
                flash(msg, "error") or redirect(url_for("index") + "#contact")
            )
        if "@" not in email or "." not in email.split("@")[-1]:
            msg = "Please enter a valid email address."
            return (jsonify({"ok": False, "error": msg}), 400) if is_json else (
                flash(msg, "error") or redirect(url_for("index") + "#contact")
            )
        if len(message) < 10:
            msg = "Please enter a message of at least 10 characters."
            return (jsonify({"ok": False, "error": msg}), 400) if is_json else (
                flash(msg, "error") or redirect(url_for("index") + "#contact")
            )

        entry = ContactMessage(
            name=name[:120],
            email=email[:150],
            subject=subject[:200] if subject else "Portfolio Inquiry",
            message=message[:2000],
        )
        db.session.add(entry)
        db.session.commit()

        success_msg = "Thank you! Your message has been received."
        if is_json:
            return jsonify({"ok": True, "message": success_msg}), 201
        flash(success_msg, "success")
        return redirect(url_for("index") + "#contact")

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
            validate_csrf_token()
            username = (request.form.get("username") or "").strip()
            password = request.form.get("password") or ""

            expected_username = os.environ.get("ADMIN_USERNAME", "admin")
            expected_password = os.environ.get("ADMIN_PASSWORD", "admin123")

            valid_user = hmac.compare_digest(username, expected_username)
            valid_pass = hmac.compare_digest(password, expected_password)

            if valid_user and valid_pass:
                login_user(AdminUser(username=expected_username), remember=True)
                flash("Welcome back! Signed in to Admin Dashboard.", "success")
                next_page = request.args.get("next")
                if is_safe_redirect_target(next_page):
                    return redirect(next_page)
                return redirect(url_for("admin_dashboard"))

            flash("Invalid username or password. Please try again.", "error")

        return render_template("login.html", profile=PORTFOLIO_PROFILE)

    @app.route("/admin/logout", methods=["POST"])
    @login_required
    def admin_logout():
        validate_csrf_token()
        logout_user()
        flash("You have been signed out.", "info")
        return redirect(url_for("admin_login"))

    @app.route("/admin/dashboard")
    @login_required
    def admin_dashboard():
        projects = Project.query.order_by(
            Project.display_order.asc(), Project.created_at.desc()
        ).all()
        messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
        profile_image_setting = get_setting("profile_image", "img/profile-avatar.svg")
        if profile_image_setting and not profile_image_setting.startswith("img/"):
            profile_image_path = f"uploads/{profile_image_setting}"
            has_custom_profile_photo = True
        else:
            profile_image_path = profile_image_setting or "img/profile-avatar.svg"
            has_custom_profile_photo = False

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
            has_custom_profile_photo=has_custom_profile_photo,
        )

    @app.route("/admin/project/add", methods=["POST"])
    @login_required
    def add_project():
        validate_csrf_token()

        title = (request.form.get("title") or "").strip()
        subtitle = (request.form.get("subtitle") or "").strip() or None
        tech_stack = (request.form.get("tech_stack") or "").strip()
        description = (request.form.get("description") or "").strip()
        raw_live_url = request.form.get("live_url")
        raw_github_url = request.form.get("github_url")

        if not title or not tech_stack or not description:
            flash("Title, Tech Stack, and Description are required.", "error")
            return redirect(url_for("admin_dashboard"))

        live_url, live_err = normalize_optional_url(raw_live_url)
        if live_err:
            flash(f"Live Demo URL error: {live_err}", "error")
            return redirect(url_for("admin_dashboard"))

        github_url, gh_err = normalize_optional_url(raw_github_url)
        if gh_err:
            flash(f"GitHub URL error: {gh_err}", "error")
            return redirect(url_for("admin_dashboard"))

        image_filename = None
        image_file = request.files.get("image")
        if image_file and image_file.filename:
            try:
                image_filename = save_uploaded_image(image_file, prefix="project")
            except ValueError as exc:
                flash(str(exc), "error")
                return redirect(url_for("admin_dashboard"))

        max_order = db.session.query(db.func.max(Project.display_order)).scalar() or 0
        new_project = Project(
            title=title[:150],
            subtitle=subtitle[:200] if subtitle else None,
            tech_stack=tech_stack[:300],
            description=description,
            live_url=live_url,
            github_url=github_url,
            image_filename=image_filename,
            display_order=max_order + 1,
        )
        db.session.add(new_project)
        db.session.commit()

        flash(f'Project "{new_project.title}" has been added.', "success")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/project/edit/<int:project_id>", methods=["GET", "POST"])
    @login_required
    def edit_project(project_id: int):
        project = db.session.get(Project, project_id)
        if not project:
            abort(404)

        if request.method == "POST":
            validate_csrf_token()

            title = (request.form.get("title") or "").strip()
            subtitle = (request.form.get("subtitle") or "").strip() or None
            tech_stack = (request.form.get("tech_stack") or "").strip()
            description = (request.form.get("description") or "").strip()
            raw_live_url = request.form.get("live_url")
            raw_github_url = request.form.get("github_url")
            remove_image = request.form.get("remove_image") == "on"

            if not title or not tech_stack or not description:
                flash("Title, Tech Stack, and Description are required.", "error")
                return render_template("edit_project.html", project=project, profile=PORTFOLIO_PROFILE)

            live_url, live_err = normalize_optional_url(raw_live_url)
            if live_err:
                flash(f"Live Demo URL error: {live_err}", "error")
                return render_template("edit_project.html", project=project, profile=PORTFOLIO_PROFILE)

            github_url, gh_err = normalize_optional_url(raw_github_url)
            if gh_err:
                flash(f"GitHub URL error: {gh_err}", "error")
                return render_template("edit_project.html", project=project, profile=PORTFOLIO_PROFILE)

            image_file = request.files.get("image")
            if image_file and image_file.filename:
                try:
                    new_filename = save_uploaded_image(image_file, prefix="project")
                except ValueError as exc:
                    flash(str(exc), "error")
                    return render_template(
                        "edit_project.html", project=project, profile=PORTFOLIO_PROFILE
                    )
                delete_uploaded_file(project.image_filename)
                project.image_filename = new_filename
            elif remove_image:
                delete_uploaded_file(project.image_filename)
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
    def delete_project(project_id: int):
        validate_csrf_token()
        project = db.session.get(Project, project_id)
        if not project:
            abort(404)

        title = project.title
        delete_uploaded_file(project.image_filename)
        db.session.delete(project)
        db.session.commit()

        flash(f'Project "{title}" deleted successfully.', "success")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/profile-photo", methods=["POST"])
    @login_required
    def update_profile_photo():
        validate_csrf_token()
        action = request.form.get("action", "upload")
        current_setting = get_setting("profile_image", "img/profile-avatar.svg")

        if action == "reset":
            delete_uploaded_file(current_setting)
            set_setting("profile_image", "img/profile-avatar.svg")
            flash("Profile photo reset to default avatar.", "info")
            return redirect(url_for("admin_dashboard"))

        photo_file = request.files.get("profile_photo")
        if not photo_file or not photo_file.filename:
            flash("Please choose an image file to upload.", "error")
            return redirect(url_for("admin_dashboard"))

        try:
            new_filename = save_uploaded_image(photo_file, prefix="profile")
        except ValueError as exc:
            flash(str(exc), "error")
            return redirect(url_for("admin_dashboard"))

        delete_uploaded_file(current_setting)
        set_setting("profile_image", new_filename)
        flash("Profile photo updated successfully.", "success")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/message/delete/<int:message_id>", methods=["POST"])
    @login_required
    def delete_message(message_id: int):
        validate_csrf_token()
        msg = db.session.get(ContactMessage, message_id)
        if not msg:
            abort(404)
        db.session.delete(msg)
        db.session.commit()
        flash("Message deleted.", "info")
        return redirect(url_for("admin_dashboard"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_ENV") == "development", host="127.0.0.1", port=5000)
