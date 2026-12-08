from typing import List, Optional
from uuid import UUID
from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session, selectinload

from app.database.models.paper import Paper
from app.database.models.project import (
    ProjectComment,
    ProjectMember,
    ProjectPaper,
    ProjectTask,
    ResearchNote,
    ResearchProject,
)
from app.database.models.user import Profile
from app.schemas.project import (
    ProjectCommentOut,
    ProjectCreate,
    ProjectDetailOut,
    ProjectMemberOut,
    ProjectOut,
    ProjectTaskCreate,
    ProjectTaskOut,
    ProjectTaskUpdate,
    ProjectUpdate,
    ResearchNoteCreate,
    ResearchNoteOut,
    ResearchNoteUpdate,
)
from app.services.collaborators.service import are_connected
from app.services.notifications.service import create_notification, log_activity
from app.services.papers.paper_service import get_saved_paper_ids, paper_to_out


def _get_membership(db: Session, project_id: UUID, user_id: UUID) -> Optional[ProjectMember]:
    return db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )


def _require_project_access(
    db: Session, project_id: UUID, user_id: UUID, require_admin: bool = False
) -> tuple[ResearchProject, Optional[ProjectMember]]:
    project = db.scalar(
        select(ResearchProject)
        .options(
            selectinload(ResearchProject.members).selectinload(ProjectMember.profile),
            selectinload(ResearchProject.tasks),
            selectinload(ResearchProject.comments).selectinload(ProjectComment.author),
            selectinload(ResearchProject.papers).selectinload(ProjectPaper.paper).selectinload(Paper.authors),
        )
        .where(ResearchProject.id == project_id)
    )
    if project is None:
        raise LookupError("Research project not found.")

    membership = _get_membership(db, project_id, user_id)
    is_owner = project.owner_id == user_id

    if require_admin:
        if not is_owner and (membership is None or membership.role not in {"owner", "admin"}):
            raise PermissionError("Project owner or administrator permission required.")
        return project, membership

    if is_owner or membership is not None:
        return project, membership

    if project.visibility == "public":
        return project, None
    if project.visibility == "collaborators" and are_connected(db, project.owner_id, user_id):
        return project, None

    raise PermissionError("You do not have access to this private research project.")


def _to_project_out(project: ResearchProject, user_id: UUID) -> ProjectOut:
    my_role = "owner" if project.owner_id == user_id else None
    for m in project.members:
        if m.user_id == user_id:
            my_role = m.role
            break
    tasks_total = len(project.tasks)
    tasks_completed = sum(1 for t in project.tasks if t.status == "completed")
    return ProjectOut(
        id=project.id,
        owner_id=project.owner_id,
        title=project.title,
        description=project.description,
        research_topic=project.research_topic,
        objectives=project.objectives,
        visibility=project.visibility,
        status=project.status,
        start_date=project.start_date,
        expected_completion_date=project.expected_completion_date,
        my_role=my_role,
        members_count=len(project.members),
        tasks_total=tasks_total,
        tasks_completed=tasks_completed,
        papers_count=len(project.papers),
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def list_user_projects(db: Session, user_id: UUID) -> List[ProjectOut]:
    member_project_ids = select(ProjectMember.project_id).where(ProjectMember.user_id == user_id)
    projects = db.scalars(
        select(ResearchProject)
        .options(
            selectinload(ResearchProject.members),
            selectinload(ResearchProject.tasks),
            selectinload(ResearchProject.papers),
        )
        .where(
            or_(
                ResearchProject.owner_id == user_id,
                ResearchProject.id.in_(member_project_ids),
            )
        )
        .order_by(desc(ResearchProject.updated_at))
    ).all()
    return [_to_project_out(p, user_id) for p in projects]


def create_project(db: Session, owner: Profile, data: ProjectCreate) -> ProjectOut:
    project = ResearchProject(
        owner_id=owner.id,
        title=data.title.strip(),
        description=data.description.strip() if data.description else None,
        research_topic=data.research_topic.strip(),
        objectives=data.objectives.strip() if data.objectives else None,
        visibility=data.visibility,
        start_date=data.start_date,
        expected_completion_date=data.expected_completion_date,
    )
    db.add(project)
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=owner.id, role="owner"))
    log_activity(
        db,
        user_id=owner.id,
        project_id=project.id,
        action="created_project",
        entity_type="project",
        entity_id=str(project.id),
        summary=f"Created project '{project.title}'",
    )
    db.commit()
    loaded, _ = _require_project_access(db, project.id, owner.id)
    return _to_project_out(loaded, owner.id)


def get_project_detail(db: Session, project_id: UUID, user_id: UUID) -> ProjectDetailOut:
    project, _ = _require_project_access(db, project_id, user_id)
    saved_ids = get_saved_paper_ids(db, user_id)
    base = _to_project_out(project, user_id)

    member_names = {m.user_id: m.profile.full_name for m in project.members if m.profile}
    members = [
        ProjectMemberOut(
            id=m.id,
            user_id=m.user_id,
            full_name=m.profile.full_name if m.profile else "Member",
            academic_role=m.profile.academic_role if m.profile else "Researcher",
            institution=m.profile.institution if m.profile else None,
            role=m.role,
            joined_at=m.joined_at,
        )
        for m in project.members
    ]
    tasks = [
        ProjectTaskOut(
            id=t.id,
            project_id=t.project_id,
            title=t.title,
            description=t.description,
            status=t.status,
            priority=t.priority,
            assigned_to=t.assigned_to,
            assignee_name=member_names.get(t.assigned_to) if t.assigned_to else None,
            due_date=t.due_date,
            is_milestone=t.is_milestone,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )
        for t in project.tasks
    ]
    comments = [
        ProjectCommentOut(
            id=c.id,
            project_id=c.project_id,
            author_id=c.author_id,
            author_name=c.author.full_name if c.author else "Member",
            content=c.content,
            created_at=c.created_at,
        )
        for c in project.comments
    ]
    papers = [paper_to_out(pp.paper, saved_ids=saved_ids) for pp in project.papers if pp.paper]

    return ProjectDetailOut(
        **base.model_dump(),
        members=members,
        tasks=tasks,
        comments=comments,
        papers=papers,
    )


def update_project(db: Session, project_id: UUID, user_id: UUID, data: ProjectUpdate) -> ProjectOut:
    project, _ = _require_project_access(db, project_id, user_id, require_admin=True)
    for field, val in data.model_dump(exclude_unset=True).items():
        setattr(project, field, val)
    db.commit()
    db.refresh(project)
    return _to_project_out(project, user_id)


def invite_project_member(
    db: Session,
    project_id: UUID,
    actor: Profile,
    target_user_id: UUID,
    role: str = "member",
) -> ProjectMemberOut:
    project, _ = _require_project_access(db, project_id, actor.id, require_admin=True)
    if not are_connected(db, actor.id, target_user_id):
        raise PermissionError("You can only invite accepted collaborators to a project.")

    existing = _get_membership(db, project_id, target_user_id)
    if existing is not None:
        raise ValueError("Researcher is already a member of this project.")

    target = db.get(Profile, target_user_id)
    if target is None:
        raise LookupError("Target researcher not found.")

    member = ProjectMember(project_id=project_id, user_id=target_user_id, role=role)
    db.add(member)
    create_notification(
        db,
        user_id=target_user_id,
        actor_id=actor.id,
        event_type="project_invitation",
        title="Added to research project",
        message=f"{actor.full_name} added you as a {role} on '{project.title}'.",
        link=f"/projects/{project_id}",
        metadata={"project_id": str(project_id)},
    )
    log_activity(
        db,
        user_id=actor.id,
        project_id=project_id,
        action="invited_member",
        entity_type="project_member",
        entity_id=str(target_user_id),
        summary=f"Added {target.full_name} to '{project.title}'",
    )
    db.commit()
    db.refresh(member)
    return ProjectMemberOut(
        id=member.id,
        user_id=target.id,
        full_name=target.full_name,
        academic_role=target.academic_role,
        institution=target.institution,
        role=member.role,
        joined_at=member.joined_at,
    )


def add_paper_to_project(db: Session, project_id: UUID, user_id: UUID, paper_id: UUID) -> None:
    project, membership = _require_project_access(db, project_id, user_id)
    if membership is None and project.owner_id != user_id:
        raise PermissionError("Only project members can attach papers.")
    existing = db.scalar(
        select(ProjectPaper).where(
            ProjectPaper.project_id == project_id, ProjectPaper.paper_id == paper_id
        )
    )
    if existing is None:
        db.add(ProjectPaper(project_id=project_id, paper_id=paper_id, added_by=user_id))
        log_activity(
            db,
            user_id=user_id,
            project_id=project_id,
            action="added_project_paper",
            entity_type="paper",
            entity_id=str(paper_id),
            summary=f"Attached paper to '{project.title}'",
        )
        db.commit()


def create_project_task(
    db: Session, project_id: UUID, actor: Profile, data: ProjectTaskCreate
) -> ProjectTaskOut:
    project, membership = _require_project_access(db, project_id, actor.id)
    if membership is None and project.owner_id != actor.id:
        raise PermissionError("Only project members can create tasks.")

    task = ProjectTask(
        project_id=project_id,
        title=data.title.strip(),
        description=data.description,
        status=data.status,
        priority=data.priority,
        assigned_to=data.assigned_to,
        created_by=actor.id,
        due_date=data.due_date,
        is_milestone=data.is_milestone,
    )
    db.add(task)
    db.flush()

    if data.assigned_to and data.assigned_to != actor.id:
        create_notification(
            db,
            user_id=data.assigned_to,
            actor_id=actor.id,
            event_type="task_assigned",
            title="New task assigned",
            message=f"{actor.full_name} assigned '{task.title}' to you in '{project.title}'.",
            link=f"/projects/{project_id}",
            metadata={"project_id": str(project_id), "task_id": str(task.id)},
        )

    log_activity(
        db,
        user_id=actor.id,
        project_id=project_id,
        action="created_task",
        entity_type="task",
        entity_id=str(task.id),
        summary=f"Created task '{task.title}'",
    )
    db.commit()
    db.refresh(task)
    assignee = db.get(Profile, task.assigned_to) if task.assigned_to else None
    return ProjectTaskOut(
        id=task.id,
        project_id=task.project_id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        assigned_to=task.assigned_to,
        assignee_name=assignee.full_name if assignee else None,
        due_date=task.due_date,
        is_milestone=task.is_milestone,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


def update_project_task(
    db: Session, project_id: UUID, task_id: UUID, actor: Profile, data: ProjectTaskUpdate
) -> ProjectTaskOut:
    project, membership = _require_project_access(db, project_id, actor.id)
    if membership is None and project.owner_id != actor.id:
        raise PermissionError("Only project members can update tasks.")

    task = db.get(ProjectTask, task_id)
    if task is None or task.project_id != project_id:
        raise LookupError("Task not found.")

    prev_status = task.status
    for field, val in data.model_dump(exclude_unset=True).items():
        setattr(task, field, val)

    if data.status and data.status != prev_status:
        for member in project.members:
            if member.user_id != actor.id:
                create_notification(
                    db,
                    user_id=member.user_id,
                    actor_id=actor.id,
                    event_type="task_updated",
                    title="Task status updated",
                    message=f"{actor.full_name} moved '{task.title}' to {task.status.replace('_', ' ')}.",
                    link=f"/projects/{project_id}",
                    metadata={"project_id": str(project_id), "task_id": str(task.id)},
                )
    db.commit()
    db.refresh(task)
    assignee = db.get(Profile, task.assigned_to) if task.assigned_to else None
    return ProjectTaskOut(
        id=task.id,
        project_id=task.project_id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        assigned_to=task.assigned_to,
        assignee_name=assignee.full_name if assignee else None,
        due_date=task.due_date,
        is_milestone=task.is_milestone,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


def add_project_comment(
    db: Session, project_id: UUID, actor: Profile, content: str
) -> ProjectCommentOut:
    project, membership = _require_project_access(db, project_id, actor.id)
    if membership is None and project.owner_id != actor.id:
        raise PermissionError("Only project members can post comments.")

    comment = ProjectComment(project_id=project_id, author_id=actor.id, content=content.strip())
    db.add(comment)
    db.flush()

    for member in project.members:
        if member.user_id != actor.id:
            create_notification(
                db,
                user_id=member.user_id,
                actor_id=actor.id,
                event_type="project_comment",
                title=f"New comment on {project.title}",
                message=f"{actor.full_name}: {content.strip()[:120]}",
                link=f"/projects/{project_id}",
                metadata={"project_id": str(project_id)},
            )
    log_activity(
        db,
        user_id=actor.id,
        project_id=project_id,
        action="commented_project",
        entity_type="comment",
        entity_id=str(comment.id),
        summary=f"Commented on '{project.title}'",
    )
    db.commit()
    db.refresh(comment)
    return ProjectCommentOut(
        id=comment.id,
        project_id=comment.project_id,
        author_id=comment.author_id,
        author_name=actor.full_name,
        content=comment.content,
        created_at=comment.created_at,
    )


def list_notes(
    db: Session, user_id: UUID, paper_id: Optional[UUID] = None, project_id: Optional[UUID] = None
) -> List[ResearchNoteOut]:
    stmt = select(ResearchNote).where(ResearchNote.user_id == user_id)
    if paper_id:
        stmt = stmt.where(ResearchNote.paper_id == paper_id)
    if project_id:
        stmt = stmt.where(ResearchNote.project_id == project_id)
    notes = db.scalars(stmt.order_by(desc(ResearchNote.updated_at))).all()

    paper_ids = [n.paper_id for n in notes if n.paper_id]
    paper_titles = {}
    if paper_ids:
        for p in db.scalars(select(Paper).where(Paper.id.in_(paper_ids))).all():
            paper_titles[p.id] = p.title

    return [
        ResearchNoteOut(
            id=n.id,
            paper_id=n.paper_id,
            paper_title=paper_titles.get(n.paper_id) if n.paper_id else None,
            project_id=n.project_id,
            title=n.title,
            content=n.content,
            tags=n.tags or [],
            created_at=n.created_at,
            updated_at=n.updated_at,
        )
        for n in notes
    ]


def create_note(db: Session, user_id: UUID, data: ResearchNoteCreate) -> ResearchNoteOut:
    note = ResearchNote(
        user_id=user_id,
        paper_id=data.paper_id,
        project_id=data.project_id,
        title=data.title.strip(),
        content=data.content,
        tags=[t.strip() for t in data.tags if t.strip()],
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    paper = db.get(Paper, note.paper_id) if note.paper_id else None
    return ResearchNoteOut(
        id=note.id,
        paper_id=note.paper_id,
        paper_title=paper.title if paper else None,
        project_id=note.project_id,
        title=note.title,
        content=note.content,
        tags=note.tags or [],
        created_at=note.created_at,
        updated_at=note.updated_at,
    )


def update_note(db: Session, user_id: UUID, note_id: UUID, data: ResearchNoteUpdate) -> ResearchNoteOut:
    note = db.get(ResearchNote, note_id)
    if note is None or note.user_id != user_id:
        raise PermissionError("Research note not found or access denied.")
    for field, val in data.model_dump(exclude_unset=True).items():
        setattr(note, field, val)
    db.commit()
    db.refresh(note)
    paper = db.get(Paper, note.paper_id) if note.paper_id else None
    return ResearchNoteOut(
        id=note.id,
        paper_id=note.paper_id,
        paper_title=paper.title if paper else None,
        project_id=note.project_id,
        title=note.title,
        content=note.content,
        tags=note.tags or [],
        created_at=note.created_at,
        updated_at=note.updated_at,
    )


def delete_note(db: Session, user_id: UUID, note_id: UUID) -> None:
    note = db.get(ResearchNote, note_id)
    if note is None or note.user_id != user_id:
        raise PermissionError("Research note not found or access denied.")
    db.delete(note)
    db.commit()

