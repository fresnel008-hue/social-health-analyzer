from flask import Flask
from config import Config
from extensions import db, bcrypt
from routes.auth import auth

app = Flask(__name__)
app.config.from_object(Config)
app.config["SECRET_KEY"] = "cle_secrete_longue_ici"

db.init_app(app)
bcrypt.init_app(app)

app.register_blueprint(auth)

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)