from extensions import db
from datetime import datetime

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    donnees = db.relationship('SocialData', backref='user', lazy=True)

class SocialData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)

    # Utilisation
    plateforme = db.Column(db.String(50))
    temps_utilisation = db.Column(db.Float)
    frequence_publication = db.Column(db.String(50))
    heure_utilisation = db.Column(db.String(20))

    # Impact psychologique
    humeur = db.Column(db.String(30))
    niveau_stress = db.Column(db.Integer)
    niveau_anxiete = db.Column(db.Integer)
    qualite_sommeil = db.Column(db.Integer)
    sentiment_solitude = db.Column(db.Boolean)
    comparaison_sociale = db.Column(db.Boolean)

    # Habitudes
    heures_sommeil = db.Column(db.Float)
    activite_physique = db.Column(db.Boolean)
    utilisation_avant_dormir = db.Column(db.Boolean)