from django.db import migrations


OFFICES = [
    ("REGISTRAR", "Registrar", "api", 1),
    ("LIBRARY", "Library", "xml", 2),
    ("ACCOUNTING", "Accounting/Cashier", "csv", 3),
    ("STUDENT_AFFAIRS", "Student Affairs", "manual", 4),
]


def seed_offices(apps, schema_editor):
    Office = apps.get_model("offices", "Office")
    Office.objects.bulk_create(
        [
            Office(code=code, name=name, source_kind=source_kind, display_order=order)
            for code, name, source_kind, order in OFFICES
        ]
    )


def remove_offices(apps, schema_editor):
    Office = apps.get_model("offices", "Office")
    Office.objects.filter(code__in=[code for code, *_rest in OFFICES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("offices", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_offices, remove_offices),
    ]
