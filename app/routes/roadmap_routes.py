from flask import render_template,request,redirect,url_for,flash
from flask_login import login_required,current_user
from app.routes import bp
from app.models import Roadmap,RoadmapMilestone
from app.extensions import db
from app.services.roadmap_service import create_roadmap
from app.mathematics.validation_engine import validate_milestone_change

@bp.route("/roadmap",methods=["GET","POST"])
@login_required
def roadmap():
    if request.method=="POST":
        title=request.form.get("title","My training roadmap").strip()[:120] or "My training roadmap"
        create_roadmap(current_user,title,current_user.goal or "general fitness"); flash("Your profile-based, constraint-checked roadmap is ready.","success"); return redirect(url_for("main.roadmap"))
    roads=Roadmap.query.filter_by(user_id=current_user.id).order_by(Roadmap.created_at.desc()).all()
    return render_template("roadmap.html",roadmaps=roads)

@bp.route("/roadmap/milestone/<int:milestone_id>",methods=["POST"])
@login_required
def toggle_milestone(milestone_id):
    item=RoadmapMilestone.query.join(Roadmap).filter(RoadmapMilestone.id==milestone_id,Roadmap.user_id==current_user.id).first_or_404()
    target=not item.completed; check=validate_milestone_change(item,target)
    if check["is_valid"]:item.completed=target; db.session.commit(); flash("Milestone updated.","success")
    else:flash(check["failed_conditions"][0],"error")
    return redirect(url_for("main.roadmap"))
