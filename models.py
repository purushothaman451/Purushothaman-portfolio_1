from datetime import datetime, timezone
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class AdminUser(UserMixin):
    """Represents the authenticated administrator backed by environment credentials."""

    def __init__(self, username: str) -> None:
        self.id = username
        self.username = username


class Project(db.Model):
    """Portfolio project entry persisted in SQLite."""

    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    subtitle = db.Column(db.String(200), nullable=True)
    tech_stack = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text, nullable=False)
    live_url = db.Column(db.String(500), nullable=True)
    github_url = db.Column(db.String(500), nullable=True)
    image_filename = db.Column(db.String(300), nullable=True)
    display_order = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    @property
    def tech_list(self) -> list[str]:
        """Return cleaned list of technology tags."""
        if not self.tech_stack:
            return []
        return [item.strip() for item in self.tech_stack.split(",") if item.strip()]

    @property
    def description_bullets(self) -> list[str]:
        """Return cleaned bullet lines from project description."""
        if not self.description:
            return []
        bullets = []
        for raw_line in self.description.splitlines():
            cleaned = raw_line.strip().lstrip("•-*").strip()
            if cleaned:
                bullets.append(cleaned)
        return bullets

    @property
    def is_uploaded_image(self) -> bool:
        """True if image_filename points to a user-uploaded file in static/uploads/."""
        return bool(self.image_filename and not self.image_filename.startswith("img/"))

    @property
    def image_static_path(self) -> str:
        """Return path relative to static/ for rendering the project thumbnail."""
        if not self.image_filename:
            return "img/project-placeholder.svg"
        if self.image_filename.startswith("img/"):
            return self.image_filename
        return f"uploads/{self.image_filename}"


class SiteSetting(db.Model):
    """Key-value store for site-wide settings such as the profile photo."""

    __tablename__ = "site_settings"

    key = db.Column(db.String(100), primary_key=True)
    value = db.Column(db.String(500), nullable=True)


class ContactMessage(db.Model):
    """Visitor messages submitted from the portfolio contact form."""

    __tablename__ = "contact_messages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    subject = db.Column(db.String(200), nullable=True)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )


def get_setting(key: str, default: str | None = None) -> str | None:
    """Fetch a SiteSetting value by key, returning default if absent."""
    setting = db.session.get(SiteSetting, key)
    if setting and setting.value:
        return setting.value
    return default


def set_setting(key: str, value: str | None) -> None:
    """Create or update a SiteSetting key-value pair."""
    setting = db.session.get(SiteSetting, key)
    if setting:
        setting.value = value
    else:
        db.session.add(SiteSetting(key=key, value=value))
    db.session.commit()


def seed_initial_data() -> None:
    """Populate SQLite with resume projects and default settings on first initialization."""
    already_seeded = db.session.get(SiteSetting, "initial_seed_complete")
    if already_seeded and already_seeded.value == "true":
        return

    if Project.query.count() == 0:
        initial_projects = [
            Project(
                title="Smart Traffic Management System",
                subtitle="Smart India Hackathon – Team Captain | Aug 2025 – Dec 2025",
                tech_stack="Python, OpenCV, TensorFlow, Machine Learning, Computer Vision",
                description=(
                    "Built a predictive computer vision model using Python (OpenCV, TensorFlow) "
                    "to identify and track vehicles from live feeds with 94% inference accuracy.\n"
                    "Integrated machine learning algorithms for real-time traffic flow analysis "
                    "and congestion reduction."
                ),
                live_url=None,
                github_url=None,
                image_filename="img/project-traffic.svg",
                display_order=1,
            ),
            Project(
                title="Student Hostel Management System (GoPass)",
                subtitle="Full-Stack Web Platform",
                tech_stack="HTML5, CSS3, JavaScript, Python, Flask, Supabase, Vercel",
                description=(
                    "Architected and deployed a full-stack hostel management platform using HTML5, "
                    "CSS3, JavaScript, and Python (Flask) to completely digitalize student leave "
                    "letter and gate-pass permissions.\n"
                    "Integrated with Supabase for cloud database persistence and deployed on Vercel "
                    "for fast, reliable institutional access."
                ),
                live_url=None,
                github_url=None,
                image_filename="img/project-gopass.svg",
                display_order=2,
            ),
            Project(
                title="Interactive Educational Technology & Games",
                subtitle="Full-Stack EdTech Platform",
                tech_stack="Python, Flask, JavaScript, Tailwind CSS, SQLite",
                description=(
                    "Engineered dynamic web-based educational platforms using Python (Flask), "
                    "JavaScript, Tailwind CSS, and SQLite.\n"
                    "Featured a 25-stage 'Math Marathon' matrix alongside multi-level Chemistry "
                    "and English grammar modules with real-time score tracking."
                ),
                live_url=None,
                github_url=None,
                image_filename="img/project-edtech.svg",
                display_order=3,
            ),
        ]
        db.session.add_all(initial_projects)

    if not db.session.get(SiteSetting, "profile_image"):
        db.session.add(SiteSetting(key="profile_image", value="img/profile-avatar.svg"))

    db.session.add(SiteSetting(key="initial_seed_complete", value="true"))
    db.session.commit()
