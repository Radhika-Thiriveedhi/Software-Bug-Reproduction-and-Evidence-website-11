from services.duplicate_detection import find_similar_bugs
from tests.conftest import login_client, report_bug_post


def test_duplicate_detection_finds_similar_bug(client, app, sample_users, sample_project):
    login_client(client, "tester@test.local")
    report_bug_post(
        client,
        sample_project.id,
        "Login button not responding after entering valid password",
        description="Clicking Login on Employee Portal does nothing and throws console error.",
        affected_module="Authentication",
    )
    client.post(
        "/bugs/report",
        data={
            "project_id": str(sample_project.id),
            "title": "Exporting payroll PDF cuts off last column",
            "description": "Monthly PDF report clips net pay column.",
            "affected_module": "Payroll Exports",
        },
    )

    with app.app_context():
        matches = find_similar_bugs(
            title="Login button fails to respond with valid credentials",
            description="Employee Portal login button does nothing on click",
            affected_module="Authentication",
            project_id=sample_project.id,
        )
        assert len(matches) >= 1
        assert "Login button" in matches[0]["title"]
        assert matches[0]["similarity_percent"] >= 35


def test_duplicate_api_endpoint_returns_json(client, app, sample_users, sample_project):
    login_client(client, "tester@test.local")
    client.post(
        "/bugs/report",
        data={
            "project_id": str(sample_project.id),
            "title": "Checkout promo code removes free shipping",
            "affected_module": "Checkout",
        },
    )

    res = client.post(
        "/bugs/api/check-duplicates",
        json={
            "title": "Promo code strips free shipping in checkout",
            "affected_module": "Checkout",
            "project_id": sample_project.id,
        },
    )
    assert res.status_code == 200
    data = res.get_json()
    assert len(data["matches"]) == 1
    assert data["matches"][0]["bug_code"] == "EMP-101"


def test_strong_duplicate_match_classifier():
    from services.duplicate_detection import is_strong_duplicate_match

    assert is_strong_duplicate_match(65) is True
    assert is_strong_duplicate_match(40) is False

def test_duplicate_check_short_payload_returns_empty_matches(client, sample_users):
    login_client(client, 'tester@test.local')
    res = client.post('/bugs/api/check-duplicates', json={'title': 'hi', 'description': ''})
    assert res.status_code == 200 and res.get_json()['matches'] == []

def test_count_high_confidence_duplicates():
    from services.duplicate_detection import count_high_confidence_duplicates

    assert count_high_confidence_duplicates([{'similarity_percent': 75}, {'similarity_percent': 30}], 60) == 1
