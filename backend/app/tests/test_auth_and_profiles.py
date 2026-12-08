import uuid
from app.tests.conftest import make_auth_headers


def test_health_endpoint(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"
    assert "ai_capabilities" in data


def test_protected_route_requires_auth(client):
    resp = client.get("/api/v1/profiles/me")
    assert resp.status_code == 401


def test_onboarding_and_profile_privacy(client):
    uid1 = uuid.uuid4()
    uid2 = uuid.uuid4()
    h1 = make_auth_headers(uid1, "alice.private@university.edu", "Alice Researcher")
    h2 = make_auth_headers(uid2, "bob.private@university.edu", "Bob Lecturer")

    # Complete onboarding for Alice
    resp = client.post(
        "/api/v1/profiles/me/onboarding",
        headers=h1,
        json={
            "full_name": "Alice Researcher",
            "institution": "University of Oxford",
            "department": "Computer Science",
            "academic_role": "Postgraduate Researcher",
            "areas_of_specialization": ["Natural Language Processing", "Information Retrieval"],
            "bio": "Researching scientific document retrieval.",
            "academic_skills": ["Python", "PyTorch"],
            "collaboration_interests": ["Co-authoring", "Dataset curation"],
            "research_interests": ["Natural Language Processing", "Academic Search"],
            "discoverable": True,
        },
    )
    assert resp.status_code == 200
    alice = resp.json()
    assert alice["onboarding_completed"] is True
    assert alice["email"] == "alice.private@university.edu"
    assert "Natural Language Processing" in alice["research_interests"]

    # Bob discovers researchers — must NOT see Alice's private email
    resp_disc = client.get("/api/v1/collaborators/discover", headers=h2)
    assert resp_disc.status_code == 200
    found = [r for r in resp_disc.json() if r["id"] == str(uid1)]
    assert len(found) == 1
    assert "email" not in found[0]
    assert found[0]["institution"] == "University of Oxford"

    # If Alice sets discoverable=False, Bob cannot discover her
    client.put("/api/v1/profiles/me", headers=h1, json={"discoverable": False})
    resp_disc2 = client.get("/api/v1/collaborators/discover", headers=h2)
    assert all(r["id"] != str(uid1) for r in resp_disc2.json())

