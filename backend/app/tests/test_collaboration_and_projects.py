import uuid
from app.tests.conftest import make_auth_headers


def test_collaboration_workflow_projects_tasks_and_notes(client):
    u1 = uuid.uuid4()
    u2 = uuid.uuid4()
    u3 = uuid.uuid4()
    h1 = make_auth_headers(u1, "pi@uni.edu", "Dr. Maya Lin")
    h2 = make_auth_headers(u2, "collab@uni.edu", "Sam Patel")
    h3 = make_auth_headers(u3, "stranger@uni.edu", "Outsider User")

    # Initialize profiles
    client.post(
        "/api/v1/profiles/me/onboarding",
        headers=h1,
        json={
            "full_name": "Dr. Maya Lin",
            "academic_role": "Lecturer",
            "research_interests": ["Explainable AI", "Healthcare ML"],
            "academic_skills": ["Python", "Clinical NLP"],
            "discoverable": True,
        },
    )
    client.post(
        "/api/v1/profiles/me/onboarding",
        headers=h2,
        json={
            "full_name": "Sam Patel",
            "academic_role": "Postgraduate Researcher",
            "research_interests": ["Healthcare ML", "Biostatistics"],
            "academic_skills": ["Python", "R"],
            "discoverable": True,
        },
    )

    # Create private project as Dr. Maya Lin
    proj_resp = client.post(
        "/api/v1/projects",
        headers=h1,
        json={
            "title": "Explainable Triage Models",
            "research_topic": "Healthcare ML",
            "visibility": "private",
        },
    )
    assert proj_resp.status_code == 201
    proj_id = proj_resp.json()["id"]

    # Outsider cannot view private project
    assert client.get(f"/api/v1/projects/{proj_id}", headers=h3).status_code == 403

    # Cannot invite Sam before collaboration request is accepted
    pre_invite = client.post(
        f"/api/v1/projects/{proj_id}/members",
        headers=h1,
        json={"user_id": str(u2), "role": "member"},
    )
    assert pre_invite.status_code == 403

    # Send collaboration request Maya -> Sam
    req_resp = client.post(
        "/api/v1/collaborators/requests",
        headers=h1,
        json={"receiver_id": str(u2), "message": "Would you like to collaborate on clinical XAI?"},
    )
    assert req_resp.status_code == 201
    req_id = req_resp.json()["id"]

    # Sam receives notification
    notifs = client.get("/api/v1/notifications", headers=h2).json()
    assert notifs["unread_count"] >= 1

    # Sam accepts request
    acc_resp = client.post(f"/api/v1/collaborators/requests/{req_id}/accept", headers=h2)
    assert acc_resp.status_code == 200
    assert acc_resp.json()["status"] == "accepted"

    # Now Maya can invite Sam to the project
    inv_resp = client.post(
        f"/api/v1/projects/{proj_id}/members",
        headers=h1,
        json={"user_id": str(u2), "role": "member"},
    )
    assert inv_resp.status_code == 201

    # Create and update a project task
    task_resp = client.post(
        f"/api/v1/projects/{proj_id}/tasks",
        headers=h1,
        json={"title": "Complete literature matrix", "assigned_to": str(u2), "status": "todo"},
    )
    assert task_resp.status_code == 201
    task_id = task_resp.json()["id"]

    upd_task = client.put(
        f"/api/v1/projects/{proj_id}/tasks/{task_id}",
        headers=h2,
        json={"status": "completed"},
    )
    assert upd_task.status_code == 200
    assert upd_task.json()["status"] == "completed"

    # Post comment
    comm = client.post(
        f"/api/v1/projects/{proj_id}/comments",
        headers=h2,
        json={"content": "Literature matrix is uploaded and verified."},
    )
    assert comm.status_code == 201

    # Research notes CRUD
    note = client.post(
        "/api/v1/notes",
        headers=h1,
        json={"title": "SHAP vs LIME notes", "content": "Comparing attribution stability.", "tags": ["XAI"]},
    )
    assert note.status_code == 201
    note_id = note.json()["id"]
    assert len(client.get("/api/v1/notes", headers=h1).json()) == 1
    assert client.delete(f"/api/v1/notes/{note_id}", headers=h1).status_code == 200
