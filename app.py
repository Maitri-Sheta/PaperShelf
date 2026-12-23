
import os
import re
from datetime import date

from flask import (
    Flask,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for
)

from flask_login import login_required, current_user

from flask_migrate import Migrate

from flask_login import (
    LoginManager,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash

from models import Paper, User, db


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+$")
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
MAX_EMAIL_LENGTH = 120
MAX_NAME_LENGTH = 80

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "dev-only-secret-key-change-before-deployment",
)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///papershelf.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

migrate = Migrate(app, db)

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)


def _is_valid_email(email):
    return (
        len(email) <= MAX_EMAIL_LENGTH
        and EMAIL_PATTERN.fullmatch(email) is not None
    )


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")


# Display and search papers
@app.route("/papers")
def papers():

    query = request.args.get("q", "").strip()

    if query:
        all_papers = Paper.query.filter(
            Paper.user_id == current_user.id,
            db.or_(
                Paper.title.ilike(f"%{query}%"),
                Paper.category.ilike(f"%{query}%")
            )
        ).order_by(Paper.id.desc()).all()

    else:
        all_papers = Paper.query.filter_by(user_id = current_user.id).order_by(Paper.id.desc()).all()

    return render_template(
        "papers.html",
        papers=all_papers,
        query=query
    )


# Display individual paper details
@app.route("/papers/<int:paper_id>")
def paper_details(paper_id):

    paper = Paper.query.filter_by(id=paper_id, user_id=current_user.id).first()

    if paper is None:
        abort(404)

    return render_template(
        "paper_details.html",
        paper=paper
    )


# Add a new paper
@app.route("/add-paper", methods=["GET", "POST"])
@login_required
def add_paper():

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        author = request.form.get("author", "").strip()
        year = request.form.get("year", "").strip()
        abstract = request.form.get("abstract", "").strip()

        errors = []

        if not title:
            errors.append("Enter a paper title.")

        if not category:
            errors.append("Enter a category.")

        if not author:
            errors.append("Enter the author.")

        if not abstract:
            errors.append("Enter an abstract.")

        try:
            year = int(year)
        except (ValueError, TypeError):
            errors.append("Enter a valid publication year.")
            year = None

        current_year = date.today().year

        if year is not None and not 1900 <= year <= current_year:
            errors.append(
                f"Year must be between 1900 and {current_year}."
            )

        if errors:
            return render_template(
                "add_paper.html",
                errors=errors,
                form_data=request.form,
                current_year=current_year
            ), 400

        paper = Paper(
            title=title,
            category=category,
            author=author,
            year=year,
            abstract=abstract,
            user_id=current_user.id
        )

        try:
            db.session.add(paper)
            db.session.commit()

        except Exception:
            db.session.rollback()
            raise

        return redirect(
            url_for("paper_details", paper_id=paper.id),
            code=303
        )

    return render_template(
        "add_paper.html",
        errors=[],
        form_data={},
        current_year=date.today().year
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("papers"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        errors = []
        if not name:
            errors.append("Enter your name.")
        elif len(name) > MAX_NAME_LENGTH:
            errors.append(f"Name must be {MAX_NAME_LENGTH} characters or fewer.")

        if not email:
            errors.append("Enter your email address.")
        elif not _is_valid_email(email):
            errors.append("Enter a valid email address (maximum 120 characters).")

        if not password:
            errors.append("Enter a password.")
        elif len(password) < MIN_PASSWORD_LENGTH:
            errors.append(
                f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
            )
        elif len(password) > MAX_PASSWORD_LENGTH:
            errors.append(
                f"Password must be {MAX_PASSWORD_LENGTH} characters or fewer."
            )

        if errors:
            for error in errors:
                flash(error, "danger")
            return render_template(
                "register.html",
                name=name,
                email=email,
            ), 400

        try:
            existing_user = User.query.filter(
                db.func.lower(User.email) == email
            ).first()
        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception("Could not check for an existing user")
            flash("Registration is temporarily unavailable. Please try again.", "danger")
            return render_template("register.html", name=name, email=email), 503

        if existing_user:
            flash("An account with that email already exists.", "danger")
            return render_template("register.html", name=name, email=email), 409

        hashed_password = generate_password_hash(password)

        user = User(name=name, email=email, password_hash=hashed_password)
        try:
            db.session.add(user)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            current_app.logger.exception("Account registration violated a constraint")
            flash(
                "An account with that email may already exist. Please check it and try again.",
                "danger",
            )
            return render_template("register.html", name=name, email=email), 409
        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception("Could not save the new user")
            flash("Registration is temporarily unavailable. Please try again.", "danger")
            return render_template("register.html", name=name, email=email), 503

        flash("Registration successful. You can now log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html", name="", email="")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("papers"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if (
            not _is_valid_email(email)
            or not password
            or len(password) > MAX_PASSWORD_LENGTH
        ):
            flash("Invalid email or password.", "danger")
            return render_template("login.html", email=email), 200

        try:
            user = User.query.filter(
                db.func.lower(User.email) == email
            ).first()
        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception("Could not look up a user during login")
            flash("Login is temporarily unavailable. Please try again.", "danger")
            return render_template("login.html", email=email), 503

        if user is not None and check_password_hash(user.password_hash, password):
            login_user(user)
            flash("Login successful.", "success")
            return redirect(url_for("papers"))

        flash("Invalid email or password.", "danger")
        return render_template("login.html", email=email), 200

    return render_template("login.html", email="")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/papers/<int:paper_id>/edit", methods=["GET","POST"])
@login_required
def edit_paper(paper_id):
    paper=Paper.query.filter_by(
        id=paper_id, user_id=current_user.id
    ).first_or_404()

    if request.method=="POST":
        title=request.form.get("title", "").strip()
        category=request.form.get("category", "").strip()
        author=request.form.get("author", "").strip()
        year=request.form.get("year", "").strip()
        abstract=request.form.get("abstract", "").strip()

        errors=[]

        if not title:
            errors.append("Enter a paper title.")

        if not category:
            errors.append("Enter a category.")

        if not author:
            errors.append("Enter the author.")

        if not abstract:
            errors.append("Enter an abstract.")

        try:
            year=int(year)
        except (ValueError, TypeError):
            errors.append("Enter a valid publication year.")
            year=None

        current_year=date.today().year

        if year is not None and not 1900 <= year <= current_year:
            errors.append(
                f"Year must be between 1900 and {current_year}."
            )

        if errors:
            return render_template(
                "edit_paper.html",
                paper=paper,
                errors=errors,
                form_data=request.form,
                current_year=current_year
            ), 400

        paper.title=title
        paper.category=category
        paper.author=author
        paper.year=year
        paper.abstract=abstract

        db.session.commit()
        flash("Paper updated successfully.", "success")
        return redirect(url_for("paper_details", paper_id=paper.id))
    return render_template(
        "edit_paper.html",
        paper=paper,
        errors=[],
        current_year=date.today().year
    )

@app.route("/papers/<int:paper_id>/delete", methods=["POST"])
@login_required
def delete_paper(paper_id):

    paper = Paper.query.filter_by(
        id=paper_id,
        user_id=current_user.id
    ).first_or_404()

    db.session.delete(paper)
    db.session.commit()

    flash("Paper deleted successfully!", "success")

    return redirect(url_for("papers"))



if __name__ == "__main__":
    app.run(debug=True)
