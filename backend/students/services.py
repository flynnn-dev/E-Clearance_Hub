from students.models import Student


def save_student(mapped: dict, source: str) -> str:
    """Insert or update one student, matched on student ID.

    A later sample load must not overwrite a row that already came from
    the Registrar. The Registrar is the official source.
    """
    student = Student.objects.filter(student_id=mapped["student_id"]).first()
    if (
        student is not None
        and student.source == Student.Source.REGISTRAR
        and source == Student.Source.SAMPLE
    ):
        return "skipped"

    created = student is None
    if student is None:
        student = Student(student_id=mapped["student_id"])

    student.full_name = mapped["full_name"]
    student.program = mapped["program"]
    student.year_level = str(mapped["year_level"])
    student.email = mapped.get("email") or ""
    student.enrollment_status = mapped["enrollment_status"]
    student.source = source
    student.save()
    from clearance.services import ensure_clearance

    ensure_clearance(student)
    return "created" if created else "updated"
