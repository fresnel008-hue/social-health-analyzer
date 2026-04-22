from flask import Blueprint, render_template, request, redirect
from models import db, User

main = Blueprint('main', __name__)

@main.route("/")
def home():
    users = User.query.all()  # 🔥 récupérer tous les utilisateurs
    return render_template("index.html", users=users)

@main.route("/add", methods=["POST"])
def add_user():
    username = request.form.get("username")
    email = request.form.get("email")

    new_user = User(username=username, email=email)

    db.session.add(new_user)
    db.session.commit()

    return redirect("/")