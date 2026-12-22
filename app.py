
from contextlib import closing
from datetime import date

from flask import Flask, render_template, request, abort, redirect, url_for
from database import DATABASE, get_db_connection, init_db

app = Flask(__name__)
app.config["DATABASE"] = str(DATABASE)
init_db(app.config["DATABASE"])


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

    with closing(get_db_connection(app.config["DATABASE"])) as conn:
        if query:
            all_papers = conn.execute(
                """
                SELECT * FROM papers
                WHERE title LIKE ? OR category LIKE ?
                ORDER BY id DESC
                """,
                (f"%{query}%", f"%{query}%")
            ).fetchall()
        else:
            all_papers = conn.execute(
                "SELECT * FROM papers ORDER BY id DESC"
            ).fetchall()

    return render_template(
        "papers.html",
        papers=all_papers,
        query=query
    )


# Display individual paper details
@app.route("/papers/<int:paper_id>")
def paper_details(paper_id):

    with closing(get_db_connection(app.config["DATABASE"])) as conn:
        paper = conn.execute(
            "SELECT * FROM papers WHERE id = ?",
            (paper_id,)
        ).fetchone()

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
        except ValueError:
            errors.append("Enter a valid publication year.")
            year = None

        if year is not None and not 1900 <= year <= date.today().year:
            errors.append(
                f"Year must be between 1900 and {date.today().year}."
            )

        if errors:
            return render_template(
                "add_paper.html",
                errors=errors,
                form_data=request.form,
                current_year=date.today().year
            ), 400

        with closing(get_db_connection(app.config["DATABASE"])) as conn:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO papers (title, category, author, year, abstract)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (title, category, author, year, abstract)
                )
                paper_id = cursor.lastrowid

        if paper_id is None:
            raise RuntimeError("The paper was saved without a database ID.")

        return redirect(
            url_for("paper_details", paper_id=paper_id),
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
