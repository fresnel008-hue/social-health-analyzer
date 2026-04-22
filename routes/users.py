# 🔹 PAGE EDIT
@users_bp.route("/edit/<int:id>")
def edit_user(id):
    user = User.query.get(id)
    return render_template("edit.html", user=user)# 🔹 UPDATE
@users_bp.route("/update/<int:id>", methods=["POST"])
def update_user(id):
    user = User.query.get(id)

    user.username = request.form.get("username")
    user.email = request.form.get("email")

    db.session.commit()

    return redirect("/")