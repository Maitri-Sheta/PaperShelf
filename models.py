
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Paper(db.Model):
    __tablename__ = "papers"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    year = db.Column(db.Integer)
    abstract = db.Column(db.Text, nullable=False)

    doi = db.Column(db.String(100), nullable=True)
    
    def __repr__(self):
        return f"<Paper {self.title}>"
