from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import get_current_user
from app.database.models.collaboration import ActivityLog
from app.database.models.paper import Paper, PaperView, SavedPaper
from app.database.models.user import Profile
from app.database.session import get_db
from app.schemas.profile import OnboardingRequest, ProfileOut, ProfileUpdate
from app.services.auth.profile_service import complete_onboarding, to_profile_out, update_profile
from app.services.collaborators.service import discover_researchers, list_collaboration_requests
from app.services.papers.paper_service import get_saved_paper_ids, paper_to_out
from app.services.projects.service import list_user_projects
from app.services.recommendations.service import get_paper_recommendations

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("/me", response_model=ProfileOut)
def get_my_profile(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return to_profile_out(db, current_user)


@router.put("/me", response_model=ProfileOut)
def update_my_profile(
    payload: ProfileUpdate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return update_profile(db, current_user, payload)


@router.post("/me/onboarding", response_model=ProfileOut)
def submit_onboarding(
    payload: OnboardingRequest,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return complete_onboarding(db, current_user, payload)


@router.get("/me/dashboard")
async def get_dashboard_overview(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    saved_ids = get_saved_paper_ids(db, current_user.id)

    recent_views = db.scalars(
        select(PaperView)
        .options(selectinload(PaperView.paper).selectinload(Paper.authors))
        .where(PaperView.user_id == current_user.id)
        .order_by(desc(PaperView.viewed_at))
        .limit(5)
    ).all()
    recently_viewed = [paper_to_out(v.paper, saved_ids=saved_ids) for v in recent_views if v.paper]

    recent_saves = db.scalars(
        select(SavedPaper)
        .options(selectinload(SavedPaper.paper).selectinload(Paper.authors))
        .where(SavedPaper.user_id == current_user.id)
        .order_by(desc(SavedPaper.saved_at))
        .limit(5)
    ).all()
    recently_saved = [paper_to_out(s.paper, saved_ids=saved_ids) for s in recent_saves if s.paper]

    recommendations = await get_paper_recommendations(db, current_user, limit=5)
    suggested_researchers = discover_researchers(db, current_user, limit=4)
    projects = list_user_projects(db, current_user.id)
    active_projects = [p for p in projects if p.status == "active"][:5]

    collab_reqs = list_collaboration_requests(db, current_user.id)
    recent_activities = db.scalars(
        select(ActivityLog)
        .where(ActivityLog.user_id == current_user.id)
        .order_by(desc(ActivityLog.created_at))
        .limit(10)
    ).all()

    # Build real 7-day activity series from activity_logs
    today = datetime.now(timezone.utc).date()
    day_counts = {(today - timedelta(days=i)).isoformat(): 0 for i in range(6, -1, -1)}
    for act in db.scalars(
        select(ActivityLog).where(
            ActivityLog.user_id == current_user.id,
            ActivityLog.created_at >= datetime.now(timezone.utc) - timedelta(days=7),
        )
    ).all():
        d_str = act.created_at.date().isoformat()
        if d_str in day_counts:
            day_counts[d_str] += 1

    activity_series = [{"date": d, "actions": c} for d, c in day_counts.items()]

    return {
        "profile": to_profile_out(db, current_user),
        "counts": {
            "saved_papers": len(saved_ids),
            "active_projects": len(active_projects),
            "pending_requests": len([r for r in collab_reqs["incoming"] if r.status == "pending"]),
            "viewed_papers": len(recently_viewed),
        },
        "recently_viewed": recently_viewed,
        "recently_saved": recently_saved,
        "recommended_papers": recommendations,
        "suggested_researchers": suggested_researchers,
        "active_projects": active_projects,
        "recent_collaboration": collab_reqs["incoming"][:4] + collab_reqs["outgoing"][:4],
        "recent_activities": [
            {
                "id": str(a.id),
                "action": a.action,
                "summary": a.summary,
                "created_at": a.created_at.isoformat(),
            }
            for a in recent_activities
        ],
        "activity_series": activity_series,
    }

