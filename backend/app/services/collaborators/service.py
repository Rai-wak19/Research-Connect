from typing import Dict, List, Optional, Tuple
from uuid import UUID
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine
from sqlalchemy import and_, desc, or_, select
from sqlalchemy.orm import Session, selectinload

from app.database.models.collaboration import CollaborationRequest, ResearcherConnection
from app.database.models.project import ResearchProject
from app.database.models.user import Profile
from app.schemas.collaboration import CollaborationRequestOut
from app.schemas.profile import PublicProfileOut
from app.services.notifications.service import create_notification, log_activity


def _canonical_pair(u1: UUID, u2: UUID) -> Tuple[UUID, UUID]:
    return (u1, u2) if str(u1) < str(u2) else (u2, u1)


def are_connected(db: Session, u1: UUID, u2: UUID) -> bool:
    a, b = _canonical_pair(u1, u2)
    return (
        db.scalar(
            select(ResearcherConnection).where(
                ResearcherConnection.user_a_id == a,
                ResearcherConnection.user_b_id == b,
            )
        )
        is not None
    )


def _profile_feature_text(profile: Profile) -> str:
    interests = [i.topic for i in profile.interests]
    parts = (
        interests
        + (profile.areas_of_specialization or [])
        + (profile.academic_skills or [])
        + (profile.collaboration_interests or [])
        + [profile.institution or "", profile.department or "", profile.bio or ""]
    )
    return " ".join(p for p in parts if p).strip()


def discover_researchers(
    db: Session,
    current_user: Profile,
    query: Optional[str] = None,
    institution: Optional[str] = None,
    role: Optional[str] = None,
    limit: int = 20,
) -> List[PublicProfileOut]:
    me = db.scalar(
        select(Profile).options(selectinload(Profile.interests)).where(Profile.id == current_user.id)
    ) or current_user

    candidates = list(
        db.scalars(
            select(Profile)
            .options(selectinload(Profile.interests))
            .where(Profile.discoverable.is_(True), Profile.id != current_user.id)
        ).all()
    )

    if institution:
        inst_q = institution.strip().lower()
        candidates = [c for c in candidates if c.institution and inst_q in c.institution.lower()]
    if role:
        role_q = role.strip().lower()
        candidates = [c for c in candidates if role_q in c.academic_role.lower()]
    if query:
        q = query.strip().lower()
        candidates = [
            c
            for c in candidates
            if q in c.full_name.lower()
            or q in (c.institution or "").lower()
            or q in (c.department or "").lower()
            or q in _profile_feature_text(c).lower()
        ]

    if not candidates:
        return []

    # Connection & pending request lookups
    conns = db.scalars(
        select(ResearcherConnection).where(
            or_(
                ResearcherConnection.user_a_id == current_user.id,
                ResearcherConnection.user_b_id == current_user.id,
            )
        )
    ).all()
    connected_ids = {
        c.user_b_id if c.user_a_id == current_user.id else c.user_a_id for c in conns
    }

    pending_reqs = db.scalars(
        select(CollaborationRequest).where(
            CollaborationRequest.status == "pending",
            or_(
                CollaborationRequest.sender_id == current_user.id,
                CollaborationRequest.receiver_id == current_user.id,
            ),
        )
    ).all()
    sent_pending = {r.receiver_id for r in pending_reqs if r.sender_id == current_user.id}
    recv_pending = {r.sender_id for r in pending_reqs if r.receiver_id == current_user.id}

    # Public project counts
    pub_projects = db.scalars(
        select(ResearchProject.owner_id).where(ResearchProject.visibility == "public")
    ).all()
    proj_counts: Dict[UUID, int] = {}
    for owner_id in pub_projects:
        proj_counts[owner_id] = proj_counts.get(owner_id, 0) + 1

    # Compute similarity score with scikit-learn TF-IDF + exact overlap
    me_text = _profile_feature_text(me)
    me_terms = {
        t.lower()
        for t in (
            [i.topic for i in me.interests]
            + (me.areas_of_specialization or [])
            + (me.academic_skills or [])
            + (me.collaboration_interests or [])
        )
    }

    tfidf_sims = [0.0] * len(candidates)
    if me_text:
        try:
            docs = [me_text] + [_profile_feature_text(c) or c.academic_role for c in candidates]
            vec = TfidfVectorizer(stop_words="english")
            mat = vec.fit_transform(docs)
            tfidf_sims = sk_cosine(mat[0:1], mat[1:]).flatten().tolist()
        except ValueError:
            pass

    results: List[PublicProfileOut] = []
    for cand, sim in zip(candidates, tfidf_sims):
        cand_interests = [i.topic for i in cand.interests]
        cand_terms = {
            t.lower()
            for t in (
                cand_interests
                + (cand.areas_of_specialization or [])
                + (cand.academic_skills or [])
                + (cand.collaboration_interests or [])
            )
        }
        overlap = sorted(me_terms & cand_terms)
        overlap_bonus = min(0.5, 0.15 * len(overlap))
        score = round(min(1.0, float(sim) + overlap_bonus), 3)

        if overlap:
            reason = f"Your interests or skills overlap in {', '.join(overlap[:3])}."
        elif cand.institution and me.institution and cand.institution.lower() == me.institution.lower():
            reason = f"Shares an academic affiliation at {cand.institution}."
        elif float(sim) > 0.08:
            reason = "Related research focus and academic background."
        else:
            reason = "Active researcher on ResearchConnect AI."

        if cand.id in connected_ids:
            conn_status = "connected"
        elif cand.id in sent_pending:
            conn_status = "pending_sent"
        elif cand.id in recv_pending:
            conn_status = "pending_received"
        else:
            conn_status = "none"

        results.append(
            PublicProfileOut(
                id=cand.id,
                full_name=cand.full_name,
                avatar_url=cand.avatar_url,
                institution=cand.institution,
                department=cand.department,
                academic_role=cand.academic_role,
                areas_of_specialization=cand.areas_of_specialization or [],
                bio=cand.bio,
                academic_skills=cand.academic_skills or [],
                collaboration_interests=cand.collaboration_interests or [],
                research_interests=cand_interests,
                public_projects_count=proj_counts.get(cand.id, 0),
                match_score=score,
                match_reason=reason,
                connection_status=conn_status,
            )
        )

    results.sort(key=lambda r: (r.match_score or 0.0, r.public_projects_count), reverse=True)
    return results[:limit]


def _req_to_out(req: CollaborationRequest) -> CollaborationRequestOut:
    return CollaborationRequestOut(
        id=req.id,
        sender_id=req.sender_id,
        receiver_id=req.receiver_id,
        sender_name=req.sender.full_name if req.sender else "Researcher",
        sender_role=req.sender.academic_role if req.sender else "Researcher",
        sender_institution=req.sender.institution if req.sender else None,
        receiver_name=req.receiver.full_name if req.receiver else "Researcher",
        receiver_role=req.receiver.academic_role if req.receiver else "Researcher",
        receiver_institution=req.receiver.institution if req.receiver else None,
        message=req.message,
        status=req.status,
        created_at=req.created_at,
        updated_at=req.updated_at,
    )


def send_collaboration_request(
    db: Session,
    sender: Profile,
    receiver_id: UUID,
    message: Optional[str] = None,
) -> CollaborationRequestOut:
    if sender.id == receiver_id:
        raise ValueError("You cannot send a collaboration request to yourself.")

    receiver = db.get(Profile, receiver_id)
    if receiver is None or not receiver.discoverable:
        raise LookupError("Researcher profile not found or unavailable for collaboration.")

    if are_connected(db, sender.id, receiver_id):
        raise ValueError("You are already connected with this researcher.")

    existing = db.scalar(
        select(CollaborationRequest).where(
            CollaborationRequest.status == "pending",
            or_(
                and_(
                    CollaborationRequest.sender_id == sender.id,
                    CollaborationRequest.receiver_id == receiver_id,
                ),
                and_(
                    CollaborationRequest.sender_id == receiver_id,
                    CollaborationRequest.receiver_id == sender.id,
                ),
            ),
        )
    )
    if existing is not None:
        raise ValueError("A pending collaboration request already exists between you.")

    req = CollaborationRequest(
        sender_id=sender.id,
        receiver_id=receiver_id,
        message=message.strip() if message else None,
        status="pending",
    )
    db.add(req)
    db.flush()

    create_notification(
        db,
        user_id=receiver_id,
        actor_id=sender.id,
        event_type="collaboration_request",
        title="New collaboration request",
        message=f"{sender.full_name} sent you a collaboration request.",
        link="/researchers",
        metadata={"request_id": str(req.id)},
    )
    log_activity(
        db,
        user_id=sender.id,
        action="sent_collaboration_request",
        entity_type="collaboration_request",
        entity_id=str(req.id),
        summary=f"Sent collaboration request to {receiver.full_name}",
    )
    db.commit()
    loaded = db.scalar(
        select(CollaborationRequest)
        .options(selectinload(CollaborationRequest.sender), selectinload(CollaborationRequest.receiver))
        .where(CollaborationRequest.id == req.id)
    )
    return _req_to_out(loaded)


def respond_collaboration_request(
    db: Session,
    actor: Profile,
    request_id: UUID,
    action: str,  # accept | reject | withdraw
) -> CollaborationRequestOut:
    req = db.scalar(
        select(CollaborationRequest)
        .options(selectinload(CollaborationRequest.sender), selectinload(CollaborationRequest.receiver))
        .where(CollaborationRequest.id == request_id)
    )
    if req is None:
        raise LookupError("Collaboration request not found.")
    if req.status != "pending":
        raise ValueError(f"Request is already {req.status}.")

    if action == "withdraw":
        if req.sender_id != actor.id:
            raise PermissionError("Only the sender can withdraw a request.")
        req.status = "withdrawn"
    elif action in {"accept", "reject"}:
        if req.receiver_id != actor.id:
            raise PermissionError("Only the recipient can accept or reject a request.")
        req.status = "accepted" if action == "accept" else "rejected"
        if action == "accept":
            a, b = _canonical_pair(req.sender_id, req.receiver_id)
            if not are_connected(db, a, b):
                db.add(ResearcherConnection(user_a_id=a, user_b_id=b, request_id=req.id))
            create_notification(
                db,
                user_id=req.sender_id,
                actor_id=actor.id,
                event_type="collaboration_accepted",
                title="Collaboration request accepted",
                message=f"{actor.full_name} accepted your collaboration request.",
                link="/researchers",
                metadata={"request_id": str(req.id)},
            )
    else:
        raise ValueError("Invalid action.")

    db.commit()
    db.refresh(req)
    return _req_to_out(req)


def list_collaboration_requests(db: Session, user_id: UUID) -> Dict[str, List[CollaborationRequestOut]]:
    rows = db.scalars(
        select(CollaborationRequest)
        .options(selectinload(CollaborationRequest.sender), selectinload(CollaborationRequest.receiver))
        .where(
            or_(
                CollaborationRequest.sender_id == user_id,
                CollaborationRequest.receiver_id == user_id,
            )
        )
        .order_by(desc(CollaborationRequest.updated_at))
    ).all()
    incoming = [_req_to_out(r) for r in rows if r.receiver_id == user_id]
    outgoing = [_req_to_out(r) for r in rows if r.sender_id == user_id]
    return {"incoming": incoming, "outgoing": outgoing}


def list_connected_researchers(db: Session, user_id: UUID) -> List[PublicProfileOut]:
    conns = db.scalars(
        select(ResearcherConnection).where(
            or_(
                ResearcherConnection.user_a_id == user_id,
                ResearcherConnection.user_b_id == user_id,
            )
        )
    ).all()
    other_ids = [c.user_b_id if c.user_a_id == user_id else c.user_a_id for c in conns]
    if not other_ids:
        return []
    profiles = db.scalars(
        select(Profile).options(selectinload(Profile.interests)).where(Profile.id.in_(other_ids))
    ).all()
    return [
        PublicProfileOut(
            id=p.id,
            full_name=p.full_name,
            avatar_url=p.avatar_url,
            institution=p.institution,
            department=p.department,
            academic_role=p.academic_role,
            areas_of_specialization=p.areas_of_specialization or [],
            bio=p.bio,
            academic_skills=p.academic_skills or [],
            collaboration_interests=p.collaboration_interests or [],
            research_interests=[i.topic for i in p.interests],
            connection_status="connected",
        )
        for p in profiles
    ]

