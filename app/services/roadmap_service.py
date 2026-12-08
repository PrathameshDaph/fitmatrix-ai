from app.extensions import db
from app.models import Roadmap, RoadmapMilestone

def create_roadmap(user, title, goal):
    from app.services.recommendation_service import recommend
    suggestion=recommend(user)
    category=suggestion["category"]
    exercises=suggestion["exercises"]
    examples=", ".join(ex.name for ex in exercises[:2]) or "an activity from your eligible exercise library"
    focus={"Cardio":"comfortable cardio and endurance","Mobility":"mobility and flexibility","Strength":"strength practice","Bodyweight":"accessible bodyweight movement"}.get(category,"general movement")
    experience=user.experience or "beginner"
    session_time=max(5,min(user.workout_minutes or 30,180))
    roadmap=Roadmap(user_id=user.id,title=title[:120],goal=goal)
    stages=[
        (f"Start with {focus}",f"Your profile suggests {category.lower()} activities at {experience} experience level. Try {examples} within your preferred {session_time}-minute session window."),
        ("Build a repeatable rhythm",f"Use your available equipment ({user.equipment or 'bodyweight'}) and choose a schedule that leaves room for recovery."),
        ("Review and adjust","Use your own workout history and comfort level to decide what to repeat or change."),
        ("Refresh your next steps","Update your profile as preferences change, then generate a new roadmap with current eligible suggestions."),
    ]
    db.session.add(roadmap); db.session.flush(); previous=None
    for i,(name,desc) in enumerate(stages,1):
        item=RoadmapMilestone(roadmap_id=roadmap.id,title=name,description=desc,position=i,prerequisite_id=previous)
        db.session.add(item); db.session.flush(); previous=item.id
    db.session.commit(); return roadmap
