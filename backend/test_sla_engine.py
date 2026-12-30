from datetime import datetime, timedelta

from sla_engine import calculate_sla_status


def test_active_stage_under_24_hours_is_approaching():
    deadline = datetime.utcnow() + timedelta(hours=12)
    result = calculate_sla_status(deadline)
    assert result["status"] == "SLA_APPROACHING"
    assert result["is_breached"] is False
    assert result["hours_remaining"] <= 12


def test_active_stage_with_more_than_24_hours_is_on_track():
    deadline = datetime.utcnow() + timedelta(hours=36)
    result = calculate_sla_status(deadline)
    assert result["status"] == "ON_TRACK"
    assert result["is_breached"] is False


def test_completed_stage_at_deadline_is_on_time():
    deadline = datetime.utcnow() - timedelta(hours=1)
    result = calculate_sla_status(deadline, completed_at=deadline)
    assert result["status"] == "COMPLETED_ON_TIME"
    assert result["is_breached"] is False
    assert result["delay_hours"] == 0


def test_completed_stage_after_deadline_is_delayed():
    deadline = datetime.utcnow() - timedelta(hours=3)
    completed = deadline + timedelta(hours=2)
    result = calculate_sla_status(deadline, completed_at=completed)
    assert result["status"] == "COMPLETED_DELAYED"
    assert result["is_breached"] is True
    assert result["delay_hours"] == 2


def test_active_stage_past_deadline_reports_overdue():
    deadline = datetime.utcnow() - timedelta(hours=27)
    result = calculate_sla_status(deadline)
    assert result["status"] == "SLA_BREACHED"
    assert result["is_breached"] is True
    assert result["delay_hours"] >= 27


def test_partial_hour_overdue_is_not_reported_as_zero_hours():
    deadline = datetime.utcnow() - timedelta(minutes=30)
    result = calculate_sla_status(deadline)
    assert result["status"] == "SLA_BREACHED"
    assert result["delay_hours"] == 1
    assert result["time_remaining_str"] == "Overdue by 0d 1h"


def test_partial_hour_completion_delay_rounds_up():
    deadline = datetime.utcnow() - timedelta(hours=1)
    completed = deadline + timedelta(minutes=30)
    result = calculate_sla_status(deadline, completed_at=completed)
    assert result["status"] == "COMPLETED_DELAYED"
    assert result["delay_hours"] == 1
