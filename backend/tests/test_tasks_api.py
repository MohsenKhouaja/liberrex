import os

from fastapi.testclient import TestClient

from app.main import app


def employee_token(client: TestClient, number: int) -> str:
    response = client.post(
        "/api/auth/login",
        json={
            "email": f"employee{number}@liberrex.test",
            "password": os.environ["DEMO_PASSWORD"],
        },
    )
    assert response.status_code == 200
    return response.json()["data"]["access_token"]


def manager_token(client: TestClient, number: int) -> str:
    response = client.post(
        "/api/auth/login",
        json={
            "email": f"manager{number}@liberrex.test",
            "password": os.environ["DEMO_PASSWORD"],
        },
    )
    assert response.status_code == 200
    return response.json()["data"]["access_token"]


def test_employee_list_contains_five_seeded_tasks_in_varied_states():
    with TestClient(app) as client:
        token = employee_token(client, 1)
        response = client.get("/api/tasks?limit=100", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    examples = [task for task in response.json()["data"] if task["title"].startswith("Sample: ")]
    assert len(examples) == 5
    assert {task["status"] for task in examples} == {
        "DRAFT", "SUBMITTED", "APPROVED", "REJECTED", "CANCELLED"
    }


def test_manager_can_list_and_view_assigned_employees_tasks_in_every_status():
    with TestClient(app) as client:
        manager = manager_token(client, 1)
        other_manager = manager_token(client, 2)
        listed = client.get(
            "/api/tasks?limit=100", headers={"Authorization": f"Bearer {manager}"}
        )
        examples = [
            task for task in listed.json()["data"] if task["title"].startswith("Sample: ")
        ]
        draft = next(task for task in examples if task["status"] == "DRAFT")
        approved = next(task for task in examples if task["status"] == "APPROVED")
        draft_view = client.get(
            f"/api/tasks/{draft['id']}", headers={"Authorization": f"Bearer {manager}"}
        )
        approved_view = client.get(
            f"/api/tasks/{approved['id']}", headers={"Authorization": f"Bearer {manager}"}
        )
        second_manager_view = client.get(
            f"/api/tasks/{draft['id']}",
            headers={"Authorization": f"Bearer {other_manager}"},
        )

    assert listed.status_code == 200
    assert {task["status"] for task in examples} == {
        "DRAFT", "SUBMITTED", "APPROVED", "REJECTED", "CANCELLED"
    }
    assert draft_view.status_code == 200
    assert approved_view.status_code == 200
    assert draft_view.json()["data"]["available_actions"] == []
    assert approved_view.json()["data"]["available_actions"] == []
    assert second_manager_view.status_code == 200


def test_employee_can_create_a_draft_task():
    with TestClient(app) as client:
        token = employee_token(client, 1)
        response = client.post(
            "/api/tasks",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "Prepare demo", "description": "Show the workflow."},
        )

    assert response.status_code == 201
    assert response.json()["data"]["status"] == "DRAFT"
    assert response.json()["data"]["title"] == "Prepare demo"


def test_employee_cannot_read_another_employees_task():
    with TestClient(app) as client:
        owner_token = employee_token(client, 1)
        other_token = employee_token(client, 2)
        created = client.post(
            "/api/tasks",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={"title": "Private task", "description": "Only the creator can see this."},
        ).json()["data"]
        owner_response = client.get(
            f"/api/tasks/{created['id']}",
            headers={"Authorization": f"Bearer {owner_token}"},
        )
        response = client.get(
            f"/api/tasks/{created['id']}",
            headers={"Authorization": f"Bearer {other_token}"},
        )

    assert owner_response.status_code == 200
    assert response.status_code == 404


def test_ordinary_edit_rejects_status_changes():
    with TestClient(app) as client:
        token = employee_token(client, 1)
        created = client.post(
            "/api/tasks",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "Editable task", "description": "Still a draft."},
        ).json()["data"]
        response = client.patch(
            f"/api/tasks/{created['id']}",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "Changed", "status": "APPROVED"},
        )
        after = client.get(
            f"/api/tasks/{created['id']}", headers={"Authorization": f"Bearer {token}"}
        )

    assert response.status_code == 422
    assert after.json()["data"]["status"] == "DRAFT"


def test_ordinary_edit_rejects_null_title():
    with TestClient(app) as client:
        token = employee_token(client, 1)
        created = client.post(
            "/api/tasks",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "Valid title", "description": "Valid description."},
        ).json()["data"]
        response = client.patch(
            f"/api/tasks/{created['id']}",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": None},
        )

    assert response.status_code == 422


def test_creator_can_edit_submitted_task_without_changing_its_status():
    with TestClient(app) as client:
        employee = employee_token(client, 1)
        task_id = client.post(
            "/api/tasks",
            headers={"Authorization": f"Bearer {employee}"},
            json={"title": "Initial title", "description": "Initial description."},
        ).json()["data"]["id"]
        submitted = client.post(
            f"/api/tasks/{task_id}/actions/submit",
            headers={"Authorization": f"Bearer {employee}"},
        )
        response = client.patch(
            f"/api/tasks/{task_id}",
            headers={"Authorization": f"Bearer {employee}"},
            json={"title": "Revised title", "description": "Revised description."},
        )
        after = client.get(
            f"/api/tasks/{task_id}", headers={"Authorization": f"Bearer {employee}"}
        )

    assert submitted.status_code == 200
    assert response.status_code == 200
    assert response.json()["data"]["can_edit"] is True
    assert after.json()["data"]["title"] == "Revised title"
    assert after.json()["data"]["description"] == "Revised description."
    assert after.json()["data"]["status"] == "SUBMITTED"


def test_creator_cannot_edit_after_task_is_approved():
    with TestClient(app) as client:
        employee = employee_token(client, 1)
        manager = manager_token(client, 1)
        task_id = client.post(
            "/api/tasks",
            headers={"Authorization": f"Bearer {employee}"},
            json={"title": "Final review", "description": "Awaiting approval."},
        ).json()["data"]["id"]
        client.post(
            f"/api/tasks/{task_id}/actions/submit",
            headers={"Authorization": f"Bearer {employee}"},
        )
        client.post(
            f"/api/tasks/{task_id}/actions/approve",
            headers={"Authorization": f"Bearer {manager}"},
        )
        response = client.patch(
            f"/api/tasks/{task_id}",
            headers={"Authorization": f"Bearer {employee}"},
            json={"title": "Changed after approval"},
        )
        after = client.get(
            f"/api/tasks/{task_id}", headers={"Authorization": f"Bearer {employee}"}
        )

    assert response.status_code == 403
    assert after.json()["data"]["title"] == "Final review"
    assert after.json()["data"]["can_edit"] is False


def test_manager_cannot_edit_submitted_task():
    with TestClient(app) as client:
        manager = manager_token(client, 1)
        employee = employee_token(client, 1)
        task_id = client.post(
            "/api/tasks",
            headers={"Authorization": f"Bearer {employee}"},
            json={"title": "Employee work", "description": "For manager review."},
        ).json()["data"]["id"]
        client.post(
            f"/api/tasks/{task_id}/actions/submit",
            headers={"Authorization": f"Bearer {employee}"},
        )
        response = client.patch(
            f"/api/tasks/{task_id}",
            headers={"Authorization": f"Bearer {manager}"},
            json={"title": "Manager rewrite"},
        )

    assert response.status_code == 403


def test_employee_submits_and_assigned_manager_approves_via_available_action():
    with TestClient(app) as client:
        employee = employee_token(client, 1)
        manager = manager_token(client, 1)
        created = client.post(
            "/api/tasks",
            headers={"Authorization": f"Bearer {employee}"},
            json={"title": "Review proposal", "description": "Please approve."},
        ).json()["data"]
        task_id = created["id"]
        submitted = client.post(
            f"/api/tasks/{task_id}/actions/submit",
            headers={"Authorization": f"Bearer {employee}"},
        )
        manager_view = client.get(
            f"/api/tasks/{task_id}", headers={"Authorization": f"Bearer {manager}"}
        )
        approved = client.post(
            f"/api/tasks/{task_id}/actions/approve",
            headers={"Authorization": f"Bearer {manager}"},
        )

    assert submitted.json()["data"]["status"] == "SUBMITTED"
    assert {action["id"] for action in manager_view.json()["data"]["available_actions"]} == {
        "approve", "reject", "cancel"
    }
    assert approved.status_code == 200
    assert approved.json()["data"]["status"] == "APPROVED"


def test_second_assigned_manager_can_review_submitted_task():
    with TestClient(app) as client:
        employee = employee_token(client, 1)
        other_manager = manager_token(client, 2)
        task_id = client.post(
            "/api/tasks",
            headers={"Authorization": f"Bearer {employee}"},
            json={"title": "Scoped review", "description": "Manager one only."},
        ).json()["data"]["id"]
        client.post(
            f"/api/tasks/{task_id}/actions/submit",
            headers={"Authorization": f"Bearer {employee}"},
        )
        response = client.post(
            f"/api/tasks/{task_id}/actions/approve",
            headers={"Authorization": f"Bearer {other_manager}"},
        )

    assert response.status_code == 200


def test_manager_cannot_create_task():
    with TestClient(app) as client:
        manager = manager_token(client, 1)
        response = client.post(
            "/api/tasks",
            headers={"Authorization": f"Bearer {manager}"},
            json={"title": "Forbidden", "description": "Managers cannot create."},
        )

    assert response.status_code == 403


def test_final_task_cannot_be_rejected_again():
    with TestClient(app) as client:
        employee = employee_token(client, 1)
        manager = manager_token(client, 1)
        task_id = client.post(
            "/api/tasks",
            headers={"Authorization": f"Bearer {employee}"},
            json={"title": "One decision", "description": "Only one final state."},
        ).json()["data"]["id"]
        client.post(
            f"/api/tasks/{task_id}/actions/submit",
            headers={"Authorization": f"Bearer {employee}"},
        )
        client.post(
            f"/api/tasks/{task_id}/actions/approve",
            headers={"Authorization": f"Bearer {manager}"},
        )
        response = client.post(
            f"/api/tasks/{task_id}/actions/reject",
            headers={"Authorization": f"Bearer {manager}"},
        )

    assert response.status_code == 409
