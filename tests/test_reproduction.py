from models.bug import Bug
from models.reproduction_step import ReproductionStep
from tests.conftest import login_client


def test_add_edit_reorder_and_delete_steps(client, app, sample_users, sample_project):
    login_client(client, "tester@test.local")
    client.post(
        "/bugs/report",
        data={
            "project_id": str(sample_project.id),
            "title": "Password reset throws 500 error",
            "expected_result": "Reset email confirmation is displayed.",
            "actual_result": "Server returns HTTP 500.",
            "step_instruction[]": ["Open /reset-password", "Click Send Link"],
        },
    )

    with app.app_context():
        bug = Bug.query.first()
        bug_id = bug.id
        step1_id = bug.steps[0].id
        step2_id = bug.steps[1].id

    # Add a third step at position 2
    res = client.post(
        f"/bugs/{bug_id}/steps/add",
        data={
            "instruction": "Enter registered email address",
            "expected_result": "Email accepted",
            "position": "2",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200

    with app.app_context():
        ordered = (
            ReproductionStep.query.filter_by(bug_id=bug_id)
            .order_by(ReproductionStep.step_number.asc())
            .all()
        )
        assert [s.instruction for s in ordered] == [
            "Open /reset-password",
            "Enter registered email address",
            "Click Send Link",
        ]
        assert [s.step_number for s in ordered] == [1, 2, 3]

    # Move step 2 up to position 1
    with app.app_context():
        middle_step = ReproductionStep.query.filter_by(
            bug_id=bug_id, step_number=2
        ).first()
        middle_id = middle_step.id

    client.post(f"/steps/{middle_id}/move/up", follow_redirects=True)
    with app.app_context():
        first = ReproductionStep.query.filter_by(bug_id=bug_id, step_number=1).first()
        assert first.id == middle_id

    # Edit step
    client.post(
        f"/steps/{step1_id}/edit",
        data={"instruction": "Open /reset-password in fresh tab", "expected_result": "Form loads"},
    )
    with app.app_context():
        edited = ReproductionStep.query.filter_by(id=step1_id).first()
        assert "fresh tab" in edited.instruction

    # Delete step and check renumbering
    client.post(f"/steps/{step2_id}/delete")
    with app.app_context():
        remaining = (
            ReproductionStep.query.filter_by(bug_id=bug_id)
            .order_by(ReproductionStep.step_number.asc())
            .all()
        )
        assert [s.step_number for s in remaining] == [1, 2]

def test_add_step_empty_instruction_rejected(app, sample_users, sample_project):
    from services.reproduction_service import add_step
    from models import Bug

    bug = Bug(project_id=sample_project.id, bug_code='EMP-900', title='Step error test', reporter_id=sample_users['tester'].id)
    from extensions import db
    db.session.add(bug)
    db.session.commit()
    import pytest
    with pytest.raises(ValueError):
        add_step(bug, '   ')

def test_move_step_invalid_direction_does_not_crash(app, sample_users, sample_project):
    from extensions import db
    from models import Bug
    from services.reproduction_service import add_step, move_step

    bug = Bug(project_id=sample_project.id, bug_code='EMP-902', title='Move step test bug', reporter_id=sample_users['tester'].id)
    db.session.add(bug)
    db.session.commit()
    step = add_step(bug, 'Click button')
    move_step(step, 'up')
    assert step.step_number == 1



def test_move_step_records_history_entry(app, sample_users, sample_project):
    from extensions import db
    from models import Bug, BugHistory
    from services.reproduction_service import add_step, move_step

    bug = Bug(project_id=sample_project.id, bug_code="EMP-903", title="Reorder step history bug", reporter_id=sample_users["tester"].id)
    db.session.add(bug)
    db.session.commit()
    add_step(bug, "First action", actor_id=sample_users["tester"].id)
    s2 = add_step(bug, "Second action", actor_id=sample_users["tester"].id)
    assert move_step(s2, "up", actor_id=sample_users["developer"].id) is True
    assert BugHistory.query.filter_by(bug_id=bug.id, action_type="step_updated").count() >= 1
