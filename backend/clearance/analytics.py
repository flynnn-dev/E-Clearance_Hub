from datetime import datetime, timedelta

from django.db.models import Count, Q
from django.utils import timezone

from clearance.models import ClearanceEvent, ClearancePeriod, OfficeClearance, OverallClearance
from offices.models import Office
from students.models import Student

GRAINS = {"day", "week", "month"}
SORTS = {
    "created_at": "created_at",
    "-created_at": "-created_at",
    "student_id": "student__student_id",
    "-student_id": "-student__student_id",
    "office": "office__office_name",
    "-office": "-office__office_name",
    "status": "new_status",
    "-status": "-new_status",
}


def _rate(part: int, whole: int) -> float:
    if whole == 0:
        return 0
    return round(part * 100 / whole, 1)


def _parse_date(value: str):
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").date()


def build_analytics(user, query) -> dict:
    staff_office_id = user.assigned_office_id if user.role == "STAFF" else None
    requested_office = "" if staff_office_id else query.get("office", "").strip()
    if requested_office and requested_office not in Office.Code.values:
        raise ValueError("Office is not recognized.")

    program = query.get("program", "").strip()
    year_level = query.get("year_level", "").strip()
    status = query.get("status", "").strip()
    grain = query.get("grain", "day").strip() or "day"
    if grain not in GRAINS:
        raise ValueError("Trend must be day, week, or month.")
    if status and status not in OfficeClearance.Status.values:
        raise ValueError("Status must be CLEARED, HOLD, or PENDING.")

    try:
        date_from = _parse_date(query.get("date_from", "").strip())
        date_to = _parse_date(query.get("date_to", "").strip())
    except ValueError as error:
        raise ValueError("Dates must use YYYY-MM-DD.") from error

    period_id = query.get("period", "").strip()
    period = None
    if period_id:
        if not period_id.isdigit():
            raise ValueError("Clearance period is not recognized.")
        period = ClearancePeriod.objects.filter(pk=int(period_id)).first()
        if period is None:
            raise ValueError("Clearance period is not recognized.")
        if date_from is None and date_to is None:
            date_from = period.start_date
            date_to = period.calculated_deadline

    year = query.get("year", "").strip()
    if year and (not year.isdigit() or len(year) != 4):
        raise ValueError("Year must be a four-digit year.")

    students = Student.objects.all()
    if program:
        students = students.filter(program=program)
    if year_level:
        students = students.filter(year_level=year_level)

    office_id = staff_office_id
    if requested_office:
        office_id = Office.objects.filter(office_code=requested_office).values_list("id", flat=True).first()

    if status and office_id is not None:
        students = students.filter(office_clearances__office_id=office_id, office_clearances__status=status)
    elif status:
        students = students.filter(overall__status=status)

    student_ids = students.values("id")
    if office_id is None:
        summary_rows = OverallClearance.objects.filter(student_id__in=student_ids)
        cleared = summary_rows.filter(status=OfficeClearance.Status.CLEARED).count()
        hold = summary_rows.filter(status=OfficeClearance.Status.HOLD).count()
        pending = summary_rows.filter(status=OfficeClearance.Status.PENDING).count()
    else:
        office_rows = OfficeClearance.objects.filter(student_id__in=student_ids, office_id=office_id)
        cleared = office_rows.filter(status=OfficeClearance.Status.CLEARED).count()
        hold = office_rows.filter(status=OfficeClearance.Status.HOLD).count()
        pending = office_rows.filter(status=OfficeClearance.Status.PENDING).count()
    total_students = cleared + hold + pending

    office_scope = Office.objects.all()
    if office_id is not None:
        office_scope = office_scope.filter(pk=office_id)
    office_counts = (
        OfficeClearance.objects.filter(student_id__in=student_ids, office__in=office_scope)
        .values("office_id", "office__office_code", "office__office_name", "status")
        .annotate(total=Count("id"))
    )
    grouped: dict[int, dict] = {}
    for row in office_counts:
        bucket = grouped.setdefault(
            row["office_id"],
            {
                "office_code": row["office__office_code"],
                "office_name": row["office__office_name"],
                "cleared": 0,
                "pending": 0,
                "hold": 0,
            },
        )
        key = row["status"].lower()
        if key in bucket:
            bucket[key] = row["total"]
    offices = []
    for office in office_scope.order_by("office_name"):
        bucket = grouped.get(
            office.id,
            {"office_code": office.office_code, "office_name": office.office_name, "cleared": 0, "pending": 0, "hold": 0},
        )
        office_total = bucket["cleared"] + bucket["pending"] + bucket["hold"]
        offices.append(
            {
                **bucket,
                "total": office_total,
                "completion_rate": _rate(bucket["cleared"], office_total),
            }
        )

    events = ClearanceEvent.objects.filter(student_id__in=student_ids)
    if office_id is not None:
        events = events.filter(office_id=office_id)
    if date_from:
        start = timezone.make_aware(datetime.combine(date_from, datetime.min.time()))
        events = events.filter(created_at__gte=start)
    if date_to:
        end = timezone.make_aware(datetime.combine(date_to + timedelta(days=1), datetime.min.time()))
        events = events.filter(created_at__lt=end)
    if year and date_from is None and date_to is None:
        start = timezone.make_aware(datetime(int(year), 1, 1))
        end = timezone.make_aware(datetime(int(year) + 1, 1, 1))
        events = events.filter(created_at__gte=start, created_at__lt=end)

    cleared_events = events.filter(new_status=OfficeClearance.Status.CLEARED).values_list("created_at", "student_id")
    buckets: dict[str, set[int]] = {}
    for created_at, student_id in cleared_events:
        local = timezone.localtime(created_at)
        if grain == "month":
            key = local.strftime("%Y-%m")
        elif grain == "week":
            key = (local.date() - timedelta(days=local.weekday())).isoformat()
        else:
            key = local.date().isoformat()
        buckets.setdefault(key, set()).add(student_id)
    trend = [{"date": key, "cleared": len(student_ids)} for key, student_ids in sorted(buckets.items())]

    search = query.get("search", "").strip()
    activity = events.select_related("student", "office")
    if search:
        activity = activity.filter(Q(student__full_name__icontains=search) | Q(student__student_id__icontains=search))
    sort = SORTS.get(query.get("sort", "-created_at"), "-created_at")
    activity = activity.order_by(sort, "-id")
    page = int(query.get("page") or 1)
    page_size = int(query.get("page_size") or 6)
    count = activity.count()
    start = (page - 1) * page_size
    activity_rows = [
        {
            "id": event.id,
            "student_id": event.student.student_id,
            "full_name": event.student.full_name,
            "office_name": event.office.office_name,
            "action": "Clearance update",
            "previous_status": event.previous_status,
            "new_status": event.new_status,
            "created_at": event.created_at,
        }
        for event in activity[start : start + page_size]
    ]

    def brief(rows):
        return [
            {
                "student_id": row.student.student_id,
                "full_name": row.student.full_name,
                "office_name": row.office.office_name,
                "status": row.status,
                "hold_reason": row.hold_reason,
                "updated_at": row.updated_at,
            }
            for row in rows
        ]

    scoped = OfficeClearance.objects.filter(student_id__in=student_ids).select_related("student", "office")
    if office_id is not None:
        scoped = scoped.filter(office_id=office_id)

    periods = [
        {
            "id": item.id,
            "name": item.name,
            "start_date": item.start_date,
            "deadline_date": item.calculated_deadline,
            "year": item.start_date.year,
        }
        for item in ClearancePeriod.objects.order_by("-start_date", "-id")
    ]
    return {
        "summary": {
            "students": total_students,
            "cleared": cleared,
            "pending": pending,
            "hold": hold,
            "completion_rate": _rate(cleared, total_students),
            "offices": office_scope.count(),
        },
        "offices": offices,
        "trend": trend,
        "activities": {"count": count, "page": page, "page_size": page_size, "results": activity_rows},
        "attention": {
            "hold": brief(scoped.filter(status=OfficeClearance.Status.HOLD).order_by("-updated_at")[:5]),
            "pending": brief(scoped.filter(status=OfficeClearance.Status.PENDING).order_by("student__full_name")[:5]),
            "cleared": brief(scoped.filter(status=OfficeClearance.Status.CLEARED).order_by("-updated_at")[:5]),
        },
        "filters": {
            "programs": list(Student.objects.order_by("program").values_list("program", flat=True).distinct()),
            "year_levels": list(Student.objects.order_by("year_level").values_list("year_level", flat=True).distinct()),
            "years": sorted({item["year"] for item in periods}, reverse=True),
            "periods": periods,
        },
    }
