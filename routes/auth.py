from flask import Blueprint, render_template, request, redirect, session, send_file
from models import db, User, SocialData
from extensions import bcrypt
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
import io

auth = Blueprint('auth', __name__)


# • INDEX
@auth.route("/")
def index():
    return redirect("/login")


# • REGISTER
@auth.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        hashed_password = bcrypt.generate_password_hash(
            request.form.get("password")
        ).decode('utf-8')

        user = User(
            username=request.form.get("username"),
            email=request.form.get("email"),
            password=hashed_password
        )

        db.session.add(user)
        db.session.commit()

        return redirect("/login")

    return render_template("register.html")


# • LOGIN
@auth.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(
            email=request.form.get("email")
        ).first()

        if user and bcrypt.check_password_hash(
            user.password, request.form.get("password")
        ):
            session["user_id"] = user.id
            return redirect("/dashboard")

        return render_template("login.html", error="Email ou mot de passe incorrect")

    return render_template("login.html")


# • DASHBOARD
@auth.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    user = User.query.get(session["user_id"])
    donnees = SocialData.query.filter_by(
        user_id=session["user_id"]
    ).order_by(SocialData.date.desc()).all()

    return render_template("dashboard.html", user=user, donnees=donnees)


# • LOGOUT
@auth.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# • COLLECTE DE DONNÉES
@auth.route("/collecte", methods=["GET", "POST"])
def collecte():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        try:
            data = SocialData(
                user_id=session["user_id"],
                plateforme=request.form.get("plateforme"),
                temps_utilisation=float(request.form.get("temps_utilisation") or 0),
                frequence_publication=request.form.get("frequence_publication"),
                heure_utilisation=request.form.get("heure_utilisation"),
                humeur=request.form.get("humeur"),
                niveau_stress=int(request.form.get("niveau_stress") or 1),
                niveau_anxiete=int(request.form.get("niveau_anxiete") or 1),
                qualite_sommeil=int(request.form.get("qualite_sommeil") or 1),
                sentiment_solitude=request.form.get("sentiment_solitude") == "oui",
                comparaison_sociale=request.form.get("comparaison_sociale") == "oui",
                heures_sommeil=float(request.form.get("heures_sommeil") or 0),
                activite_physique=request.form.get("activite_physique") == "oui",
                utilisation_avant_dormir=request.form.get("utilisation_avant_dormir") == "oui"
            )
            db.session.add(data)
            db.session.commit()
            return redirect(f"/resultats/{data.id}")

        except Exception as e:
            return render_template("collecte.html", error=str(e))

    return render_template("collecte.html")


# • PROFIL
@auth.route("/profil", methods=["GET", "POST"])
def profil():
    if "user_id" not in session:
        return redirect("/login")

    user = User.query.get(session["user_id"])

    if request.method == "POST":
        user.username = request.form.get("username")
        user.email = request.form.get("email")

        nouveau_mdp = request.form.get("password")
        if nouveau_mdp:
            user.password = bcrypt.generate_password_hash(nouveau_mdp).decode('utf-8')

        db.session.commit()
        return redirect("/profil")

    donnees = SocialData.query.filter_by(user_id=session["user_id"]).all()
    total = len(donnees)
    stress_moyen = round(sum(d.niveau_stress for d in donnees) / total, 1) if total > 0 else 0
    sommeil_moyen = round(sum(d.heures_sommeil for d in donnees) / total, 1) if total > 0 else 0

    return render_template("profil.html", user=user, total=total, stress_moyen=stress_moyen, sommeil_moyen=sommeil_moyen)


# • RESULTATS
@auth.route("/resultats/<int:data_id>")
def resultats(data_id):
    if "user_id" not in session:
        return redirect("/login")

    user = User.query.get(session["user_id"])
    d = SocialData.query.get(data_id)
    toutes = SocialData.query.filter_by(user_id=session["user_id"]).all()

    score = 100
    score -= (d.niveau_stress - 1) * 10
    score -= (d.niveau_anxiete - 1) * 10
    score -= max(0, (8 - d.heures_sommeil)) * 5
    if d.utilisation_avant_dormir:
        score -= 10
    if d.sentiment_solitude:
        score -= 10
    if d.temps_utilisation > 4:
        score -= 10
    score = max(0, min(100, score))

    if score >= 70:
        niveau = "Bon"
        couleur = "#28a745"
        emoji = "🟢"
    elif score >= 40:
        niveau = "Moyen"
        couleur = "#ffc107"
        emoji = "🟡"
    else:
        niveau = "Critique"
        couleur = "#dc3545"
        emoji = "🔴"

    recommandations = []
    if d.niveau_stress >= 4:
        recommandations.append("😰 Ton niveau de stress est élevé. Essaie la méditation ou une pause digitale.")
    if d.heures_sommeil < 6:
        recommandations.append("😴 Tu dors insuffisamment. Vise 7 à 8 heures par nuit.")
    if d.utilisation_avant_dormir:
        recommandations.append("📱 Évite les réseaux sociaux 1h avant de dormir.")
    if d.temps_utilisation > 4:
        recommandations.append("⏱️ Tu passes trop de temps sur les réseaux. Essaie de limiter à 2h/jour.")
    if d.sentiment_solitude:
        recommandations.append("🤝 Tu te sens seul(e). Privilégie les interactions en personne.")
    if d.comparaison_sociale:
        recommandations.append("💪 Arrête de te comparer aux autres en ligne. Chaque parcours est unique.")
    if not d.activite_physique:
        recommandations.append("🏃 Fais au moins 30 minutes d'activité physique par jour.")
    if not recommandations:
        recommandations.append("✅ Excellent ! Continue comme ça, ta santé numérique est bonne !")

    total = len(toutes)
    stress_historique = [x.niveau_stress for x in toutes]
    temps_historique = [x.temps_utilisation for x in toutes]
    humeurs = {}
    plateformes = {}
    for x in toutes:
        humeurs[x.humeur] = humeurs.get(x.humeur, 0) + 1
        plateformes[x.plateforme] = plateformes.get(x.plateforme, 0) + 1

    return render_template("resultats.html",
        user=user, d=d, score=score, niveau=niveau,
        couleur=couleur, emoji=emoji,
        recommandations=recommandations, total=total,
        stress_historique=stress_historique,
        temps_historique=temps_historique,
        humeurs=humeurs, plateformes=plateformes
    )


# • EXPORT PDF
@auth.route("/export-pdf")
def export_pdf():
    if "user_id" not in session:
        return redirect("/login")

    user = User.query.get(session["user_id"])
    donnees = SocialData.query.filter_by(user_id=session["user_id"]).all()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    titre = Paragraph("<b>Rapport de Santé Numérique</b>", styles['Title'])
    elements.append(titre)
    elements.append(Spacer(1, 10))
    elements.append(Paragraph(f"Utilisateur : {user.username}", styles['Normal']))
    elements.append(Paragraph(f"Email : {user.email}", styles['Normal']))
    elements.append(Spacer(1, 20))

    if donnees:
        total = len(donnees)
        stress_moyen = round(sum(d.niveau_stress for d in donnees) / total, 1)
        sommeil_moyen = round(sum(d.heures_sommeil for d in donnees) / total, 1)
        temps_moyen = round(sum(d.temps_utilisation for d in donnees) / total, 1)

        elements.append(Paragraph("<b>Statistiques générales</b>", styles['Heading2']))
        elements.append(Spacer(1, 10))

        stats = [
            ["Indicateur", "Valeur"],
            ["Nombre de collectes", str(total)],
            ["Temps moyen sur les réseaux", f"{temps_moyen}h/jour"],
            ["Niveau de stress moyen", f"{stress_moyen}/5"],
            ["Heures de sommeil moyennes", f"{sommeil_moyen}h"],
        ]

        table_stats = Table(stats, colWidths=[300, 150])
        table_stats.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9ff')]),
            ('PADDING', (0, 0), (-1, -1), 10),
        ]))
        elements.append(table_stats)
        elements.append(Spacer(1, 20))

        elements.append(Paragraph("<b>Historique des collectes</b>", styles['Heading2']))
        elements.append(Spacer(1, 10))

        historique = [["Date", "Plateforme", "Temps(h)", "Humeur", "Stress", "Sommeil(h)"]]
        for d in donnees:
            historique.append([
                d.date.strftime('%d/%m/%Y'),
                d.plateforme,
                str(d.temps_utilisation),
                d.humeur,
                f"{d.niveau_stress}/5",
                str(d.heures_sommeil)
            ])

        table_hist = Table(historique, colWidths=[80, 90, 70, 80, 60, 80])
        table_hist.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#764ba2')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9ff')]),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
        ]))
        elements.append(table_hist)

    else:
        elements.append(Paragraph("Aucune donnée collectée.", styles['Normal']))

    doc.build(elements)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"rapport_{user.username}.pdf",
        mimetype='application/pdf'
    )