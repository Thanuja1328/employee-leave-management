from datetime import date, timedelta

import leave_service as service

BASE = date.today() + timedelta(days=30)


def day(offset):
    return (BASE + timedelta(days=offset)).isoformat()


def test_overlap_with_approved_request_is_blocked(db, insert_request):
    insert_request(employee_id=1, status="Approved", start=BASE, days=3)
    ok, errors = service.apply_leave(1, "Annual", day(1), day(3), "Trip")
    assert not ok
    assert "Overlaps an existing approved request" in errors[0]


def test_overlap_with_pending_request_is_blocked(db, insert_request):
    insert_request(employee_id=1, status="Pending", start=BASE, days=3)
    ok, errors = service.apply_leave(1, "Annual", day(2), day(4), "Trip")
    assert not ok
    assert "Overlaps an existing pending request" in errors[0]


def test_same_day_boundary_is_blocked(db, insert_request):
    insert_request(employee_id=1, status="Approved", start=BASE, days=3)
    ok, _ = service.apply_leave(1, "Annual", day(2), day(5), "Trip")
    assert not ok


def test_rejected_request_does_not_block(db, insert_request):
    insert_request(employee_id=1, status="Rejected", start=BASE, days=3)
    ok, _ = service.apply_leave(1, "Annual", day(1), day(2), "Trip")
    assert ok


def test_withdrawn_request_does_not_block(db, insert_request):
    insert_request(employee_id=1, status="Withdrawn", start=BASE, days=3)
    ok, _ = service.apply_leave(1, "Annual", day(1), day(2), "Trip")
    assert ok


def test_adjacent_dates_are_allowed(db, insert_request):
    insert_request(employee_id=1, status="Approved", start=BASE, days=3)
    ok, _ = service.apply_leave(1, "Annual", day(3), day(4), "Trip")
    assert ok
