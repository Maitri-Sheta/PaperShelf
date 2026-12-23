
from datetime import date

from flask import (
    Flask, render_template, request,
    abort, redirect, url_for
)

from flask_migrate import Migrate
from models import db, Paper


app = Flask(__name__)


app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///papershelf.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
migrate = Migrate(app, db)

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
            db.or_(
                Paper.title.ilike(f"%{query}%"),
                Paper.category.ilike(f"%{query}%")
            )
        ).order_by(Paper.id.desc()).all()

    else:
        all_papers = Paper.query.order_by(
            Paper.id.desc()
        ).all()

    return render_template(
        "papers.html",
        papers=all_papers,
        query=query
    )


# Display individual paper details
@app.route("/papers/<int:paper_id>")
def paper_details(paper_id):

    paper = db.session.get(Paper, paper_id)

    if paper is None:
        abort(404)

    return render_template(
        "paper_details.html",
        paper=paper
    )


# Add a new paper
@app.route("/add-paper", methods=["GET", "POST"])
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
            abstract=abstract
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


if __name__ == "__main__":
    app.run(debug=True)
