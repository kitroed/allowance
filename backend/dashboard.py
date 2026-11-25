import calendar

from flask import Blueprint
from flask_login import current_user, login_required

from catchup import annotate_running_balance, build_chart_data, get_balance, run_catchup
from models import AllowanceChange, Transaction, db, utcnow

dashboard_bp = Blueprint("dashboard", __name__)


def _unseen_changes(user):
    return db.select(AllowanceChange).filter_by(user_id=user.id, seen_at=None)


def get_allowance_change(user):
    """Net allowance change since the child last dismissed a notice, or None.

    Several unseen changes collapse into one (earliest old amount -> current
    amount); changes that cancel out show nothing.
    """
    changes = db.session.execute(
        _unseen_changes(user).order_by(AllowanceChange.created_at, AllowanceChange.id)
    ).scalars().all()
    if not changes or changes[0].old_amount == user.monthly_allowance:
        return None
    return {
        "old_amount": changes[0].old_amount,
        "new_amount": user.monthly_allowance,
        "changed_at": changes[-1].created_at.isoformat(),
    }


@dashboard_bp.route("/api/dashboard")
@login_required
def dashboard():
    run_catchup(current_user)

    balance = get_balance(current_user)

    recent = db.session.execute(
        db.select(Transaction)
        .filter_by(user_id=current_user.id)
        .order_by(Transaction.created_at.desc(), Transaction.id.desc())
        .limit(10)
    ).scalars().all()

    today = utcnow().date()
    days_in_month = calendar.monthrange(today.year, today.month)[1]

    return {
        "balance": balance,
        "monthly_allowance": current_user.monthly_allowance,
        # Same rounding as catchup, so this matches the daily income entries.
        "daily_allowance": round(current_user.monthly_allowance / days_in_month, 2),
        "allowance_change": get_allowance_change(current_user),
        "recent_transactions": annotate_running_balance(current_user, recent),
        "chart_data": build_chart_data(current_user),
    }


@dashboard_bp.route("/api/dashboard/allowance-change/dismiss", methods=["POST"])
@login_required
def dismiss_allowance_change():
    now = utcnow()
    for change in db.session.execute(_unseen_changes(current_user)).scalars():
        change.seen_at = now
    db.session.commit()
    return {"ok": True}
