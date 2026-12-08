from flask import render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user
from app.extensions import db
from app.models import User
from app.routes import bp
from app.services.weekly_plan_service import get_or_create_weekly_plan

@bp.route("/register",methods=["GET","POST"])
def register():
    if current_user.is_authenticated:return redirect(url_for("main.dashboard"))
    if request.method=="POST":
        name=request.form.get("name","").strip(); email=request.form.get("email","").strip().lower(); password=request.form.get("password","")
        age=request.form.get("age",type=int)
        if len(name)<2 or "@" not in email or len(password)<10 or age is None or not 13<=age<=110:
            flash("Enter a name, valid email, password (10+ characters), and age 13 or older.","error")
        elif User.query.filter_by(email=email).first():flash("An account with that email already exists.","error")
        else:
            user=User(name=name,email=email,age=age); user.set_password(password); db.session.add(user); db.session.commit(); get_or_create_weekly_plan(user); login_user(user); return redirect(url_for("main.dashboard"))
    return render_template("auth.html",register=True)

@bp.route("/login",methods=["GET","POST"])
def login():
    if current_user.is_authenticated:return redirect(url_for("main.dashboard"))
    if request.method=="POST":
        user=User.query.filter_by(email=request.form.get("email","").strip().lower()).first()
        if user and user.check_password(request.form.get("password","")):login_user(user); return redirect(url_for("main.dashboard"))
        flash("Email or password was not recognized.","error")
    return render_template("auth.html",register=False)

@bp.route("/logout",methods=["POST"])
def logout():logout_user(); return redirect(url_for("main.landing"))
