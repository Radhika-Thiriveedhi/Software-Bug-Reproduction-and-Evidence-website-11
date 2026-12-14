from extensions import db
from models.notification import Notification


def create_notification(
    user_id: int | None,
    message: str,
    bug_id: int | None = None,
    category: str = "info",
    commit: bool = False,
) -> Notification | None:
    """Create an in-app notification for a target user."""
    if not user_id or not message:
        return None
    note = Notification(
        user_id=user_id,
        bug_id=bug_id,
        message=message[:320],
        category=category,
        is_read=False,
    )
    db.session.add(note)
    if commit:
        db.session.commit()
    return note


def mark_notification_read(notification_id: int, user_id: int) -> bool:
    note = db.session.get(Notification, notification_id)
    if not note or note.user_id != user_id:
        return False
    note.is_read = True
    db.session.commit()
    return True


def mark_all_notifications_read(user_id: int) -> int:
    updated = Notification.query.filter_by(user_id=user_id, is_read=False).update(
        {"is_read": True}
    )
    db.session.commit()
    return updated


def count_unread_notifications(user_id: int) -> int:
    """Return unread notification count for a given user ID."""
    from models.notification import Notification

    if not user_id:
        return 0
    return Notification.query.filter_by(user_id=user_id, is_read=False).count()
