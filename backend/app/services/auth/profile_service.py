from typing import List
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models.user import Profile, ResearchInterest
from app.schemas.profile import OnboardingRequest, ProfileOut, ProfileUpdate


def sync_research_interests(db: Session, profile: Profile, topics: List[str]) -> None:
    cleaned: List[str] = []
    seen = set()
    for raw in topics:
        t = " ".join(raw.strip().split())
        norm = t.lower()
        if t and norm not in seen:
            seen.add(norm)
            cleaned.append(t)

    existing = db.scalars(
        select(ResearchInterest).where(ResearchInterest.profile_id == profile.id)
    ).all()
    for row in existing:
        if row.normalized_topic not in seen:
            db.delete(row)

    existing_norms = {row.normalized_topic for row in existing}
    for t in cleaned:
        norm = t.lower()
        if norm not in existing_norms:
            db.add(
                ResearchInterest(
                    profile_id=profile.id,
                    topic=t,
                    normalized_topic=norm,
                    weight=1.0,
                )
            )


def to_profile_out(db: Session, profile: Profile) -> ProfileOut:
    interests = db.scalars(
        select(ResearchInterest.topic).where(ResearchInterest.profile_id == profile.id)
    ).all()
    return ProfileOut(
        id=profile.id,
        email=profile.email,
        full_name=profile.full_name,
        avatar_url=profile.avatar_url,
        institution=profile.institution,
        department=profile.department,
        academic_role=profile.academic_role,
        areas_of_specialization=profile.areas_of_specialization or [],
        bio=profile.bio,
        academic_skills=profile.academic_skills or [],
        collaboration_interests=profile.collaboration_interests or [],
        discoverable=profile.discoverable,
        onboarding_completed=profile.onboarding_completed,
        research_interests=list(interests),
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


def complete_onboarding(db: Session, profile: Profile, data: OnboardingRequest) -> ProfileOut:
    profile.full_name = data.full_name.strip()
    profile.avatar_url = data.avatar_url
    profile.institution = data.institution.strip() if data.institution else None
    profile.department = data.department.strip() if data.department else None
    profile.academic_role = data.academic_role
    profile.areas_of_specialization = [s.strip() for s in data.areas_of_specialization if s.strip()]
    profile.bio = data.bio.strip() if data.bio else None
    profile.academic_skills = [s.strip() for s in data.academic_skills if s.strip()]
    profile.collaboration_interests = [s.strip() for s in data.collaboration_interests if s.strip()]
    profile.discoverable = data.discoverable
    profile.onboarding_completed = True

    sync_research_interests(db, profile, data.research_interests)
    db.commit()
    db.refresh(profile)
    return to_profile_out(db, profile)


def update_profile(db: Session, profile: Profile, data: ProfileUpdate) -> ProfileOut:
    payload = data.model_dump(exclude_unset=True)
    interests = payload.pop("research_interests", None)
    for field, value in payload.items():
        setattr(profile, field, value)
    if interests is not None:
        sync_research_interests(db, profile, interests)
    db.commit()
    db.refresh(profile)
    return to_profile_out(db, profile)

