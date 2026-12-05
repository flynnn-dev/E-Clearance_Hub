from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from offices.models import Office

OFFICES = [
    ("REGISTRAR", "Registrar", "Official student records."),
    ("LIBRARY", "Library", "Borrowed books and library fines."),
    ("ACCOUNTING", "Accounting", "Fees and outstanding balances."),
    (
        "STUDENT_AFFAIRS",
        "Student Affairs",
        "Organization requirements and unreturned equipment.",
    ),
]

# Local development accounts only. Running this command resets these passwords.
DEMO_ACCOUNTS = [
    {
        "username": "admin",
        "password": "Clearance-Lead-2026",
        "email": "admin@dnsc-clearance.local",
        "first_name": "System",
        "last_name": "Administrator",
        "role": User.Role.ADMIN,
        "office_code": None,
        "is_staff": True,
        "is_superuser": True,
    },
    {
        "username": "library_staff",
        "password": "Bookroom-Desk-2026",
        "email": "library@dnsc-clearance.local",
        "first_name": "Library",
        "last_name": "Staff",
        "role": User.Role.STAFF,
        "office_code": Office.Code.LIBRARY,
        "is_staff": False,
        "is_superuser": False,
    },
    {
        "username": "accounting_staff",
        "password": "Cashier-Desk-2026",
        "email": "accounting@dnsc-clearance.local",
        "first_name": "Accounting",
        "last_name": "Staff",
        "role": User.Role.STAFF,
        "office_code": Office.Code.ACCOUNTING,
        "is_staff": False,
        "is_superuser": False,
    },
    {
        "username": "student",
        "password": "Learner-Desk-2026",
        "email": "student@dnsc-clearance.local",
        "first_name": "Student",
        "last_name": "User",
        "role": User.Role.STUDENT,
        "office_code": None,
        "is_staff": False,
        "is_superuser": False,
    },
]


class Command(BaseCommand):
    help = "Create the four local demonstration accounts and the four offices."

    def handle(self, *args, **options):
        offices = {}
        for code, name, description in OFFICES:
            office, _created = Office.objects.update_or_create(
                office_code=code,
                defaults={"office_name": name, "description": description},
            )
            offices[code] = office

        for account in DEMO_ACCOUNTS:
            self._save_account(account, offices)

        self.stdout.write(self.style.SUCCESS("Demo offices and accounts are ready."))

    def _save_account(self, account, offices):
        office = None
        if account["office_code"] is not None:
            office = offices[account["office_code"]]

        user = User.objects.filter(username=account["username"]).first()
        if user is None:
            user = User(username=account["username"])

        user.email = account["email"]
        user.first_name = account["first_name"]
        user.last_name = account["last_name"]
        user.role = account["role"]
        user.assigned_office = office
        user.is_staff = account["is_staff"]
        user.is_superuser = account["is_superuser"]
        user.is_active = True

        try:
            validate_password(account["password"], user)
        except ValidationError as exc:
            raise CommandError(
                f"Demo password for {account['username']} was rejected: {'; '.join(exc.messages)}"
            ) from exc

        user.set_password(account["password"])
        user.save()
        self.stdout.write(f"Saved account {user.username} ({user.role})")
