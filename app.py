from flask import Flask, render_template, request, abort, redirect, url_for
from datetime import date

app = Flask(__name__)


PAPERS = [
    {
        "id": 1,
        "title": "Introduction to Machine Learning",
        "category": "Machine Learning",
        "author": "Author A",
        "year": 2023,
        "abstract": "A study of supervised and unsupervised learning."
    },
    {
        "id": 2,
        "title": "Neural Network Architectures",
        "category": "Deep Learning",
        "author": "Author B",
        "year": 2024,
        "abstract": "Understanding CNN, RNN and transformers."
    },
    {
        "id": 3,
        "title": "Retrieval Augmented Generation",
        "category": "Generative AI",
        "author": "Author C",
        "year": 2025,
        "abstract": "Combining information retrieval with LLMs."
    }
]


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/papers")
def papers():

    query = request.args.get("q", "").strip()

    filtered_papers = [
        paper for paper in PAPERS
        if query.lower() in paper["title"].lower()
        or query.lower() in paper["category"].lower()
    ]

    return render_template(
        "papers.html",
        papers=filtered_papers,
        query=query
    )


@app.route("/papers/<int:paper_id>")
def paper_details(paper_id):

    paper = next(
        (p for p in PAPERS if p["id"] == paper_id),
        None
    )

    if paper is None:
        abort(404)

    return render_template(
        "paper_details.html",
        paper=paper
    )

@app.route("/add-paper", methods=["GET", "POST"])
def add_paper():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        category = request.form.get("category", "").strip()
        year = request.form.get("year", "").strip()
        abstract = request.form.get("abstract", "").strip()

        if not all([title, author, category, year, abstract]):
            return render_template(
                "add_paper.html",
                error="All fields are required."
            ),400

        try:
            year = int(year)
            if year < 1900 or year > date.today().year:
                raise ValueError
        except ValueError:
            return render_template(
                "add_paper.html",
                error="Year must be a valid integer between 1900 and the current year."
            ),400

        categories = ["Machine Learning", "Deep Learning", "Generative AI", "Data Science", "Computer Vision", "Natural Language Processing", "Robotics", "Other"]
        if category not in categories:
            return render_template(
                "add_paper.html",
                error="Category must be one of the predefined categories."
            ),400

        new_paper ={
            "id": max((p["id"] for p in PAPERS), default=0) + 1,
            "title": title,
            "author": author,
            "category": category,
            "year": year,
            "abstract": abstract
        }
        PAPERS.append(new_paper)

        return redirect(url_for("papers"))
    return render_template("add_paper.html")

        
if __name__ == "__main__":
    app.run(debug=True)