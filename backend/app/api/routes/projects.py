from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.models.user import Profile
from app.database.session import get_db
from app.schemas.common import MessageResponse
from app.schemas.project import (
    ProjectCommentCreate,
    ProjectCommentOut,
    ProjectCreate,
    ProjectDetailOut,
    ProjectMemberInvite,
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
from app.services.projects.service import (
    add_paper_to_project,
    add_project_comment,
    create_note,
    create_project,
    create_project_task,
    delete_note,
    get_project_detail,
    invite_project_member,
    list_notes,
    list_user_projects,
    update_note,
    update_project,
    update_project_task,
)

router = APIRouter(tags=["projects-and-notes"])


@router.get("/projects", response_model=List[ProjectOut])
def get_projects(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_user_projects(db, current_user.id)


@router.post("/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_new_project(
    payload: ProjectCreate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_project(db, current_user, payload)


@router.get("/projects/{project_id}", response_model=ProjectDetailOut)
def get_project(
    project_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_project_detail(db, project_id, current_user.id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.put("/projects/{project_id}", response_model=ProjectOut)
def edit_project(
    project_id: UUID,
    payload: ProjectUpdate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return update_project(db, project_id, current_user.id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.post("/projects/{project_id}/members", response_model=ProjectMemberOut, status_code=status.HTTP_201_CREATED)
def add_member(
    project_id: UUID,
    payload: ProjectMemberInvite,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return invite_project_member(db, project_id, current_user, payload.user_id, payload.role)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/projects/{project_id}/papers/{paper_id}", response_model=MessageResponse)
def attach_paper(
    project_id: UUID,
    paper_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        add_paper_to_project(db, project_id, current_user.id, paper_id)
        return MessageResponse(message="Paper added to project")
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.post("/projects/{project_id}/tasks", response_model=ProjectTaskOut, status_code=status.HTTP_201_CREATED)
def add_task(
    project_id: UUID,
    payload: ProjectTaskCreate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return create_project_task(db, project_id, current_user, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.put("/projects/{project_id}/tasks/{task_id}", response_model=ProjectTaskOut)
def edit_task(
    project_id: UUID,
    task_id: UUID,
    payload: ProjectTaskUpdate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return update_project_task(db, project_id, task_id, current_user, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.post("/projects/{project_id}/comments", response_model=ProjectCommentOut, status_code=status.HTTP_201_CREATED)
def post_comment(
    project_id: UUID,
    payload: ProjectCommentCreate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return add_project_comment(db, project_id, current_user, payload.content)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.get("/notes", response_model=List[ResearchNoteOut])
def get_notes(
    paper_id: Optional[UUID] = Query(default=None),
    project_id: Optional[UUID] = Query(default=None),
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_notes(db, current_user.id, paper_id=paper_id, project_id=project_id)


@router.post("/notes", response_model=ResearchNoteOut, status_code=status.HTTP_201_CREATED)
def add_note(
    payload: ResearchNoteCreate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_note(db, current_user.id, payload)


@router.put("/notes/{note_id}", response_model=ResearchNoteOut)
def edit_note(
    note_id: UUID,
    payload: ResearchNoteUpdate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return update_note(db, current_user.id, note_id, payload)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@router.delete("/notes/{note_id}", response_model=MessageResponse)
def remove_note(
    note_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        delete_note(db, current_user.id, note_id)
        return MessageResponse(message="Research note deleted")
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

