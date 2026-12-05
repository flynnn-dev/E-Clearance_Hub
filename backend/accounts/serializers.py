import re

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from accounts.models import User
from accounts.validation import USERNAME_PATTERN
from offices.models import Office
from offices.serializers import OfficeSerializer
from students.models import Student
from students.serializers import StudentLinkSerializer


class AccountSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    office = OfficeSerializer(source="assigned_office", read_only=True)
    student_record = StudentLinkSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "role",
            "office",
            "student_record",
            "is_active",
        ]

    def get_full_name(self, user: User) -> str:
        name = f"{user.first_name} {user.last_name}".strip()
        return name or user.username


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(trim_whitespace=True)
    password = serializers.CharField(trim_whitespace=False, write_only=True)


class CreateAccountSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False, write_only=True)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    role = serializers.ChoiceField(choices=User.Role.choices)
    office_code = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    student_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def validate_username(self, value: str) -> str:
        if not USERNAME_PATTERN.fullmatch(value):
            raise serializers.ValidationError(
                "Use 3 to 150 letters, numbers, dots, underscores, or hyphens."
            )
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("That username is already in use.")
        return value

    def validate(self, attrs):
        office_code = attrs.get("office_code") or None
        if office_code is not None and office_code not in Office.Code.values:
            raise serializers.ValidationError({"office_code": "Unknown office."})

        role = attrs["role"]
        if role == User.Role.STAFF and office_code is None:
            raise serializers.ValidationError(
                {"office_code": "Staff accounts must be assigned to one office."}
            )
        if role == User.Role.STUDENT and office_code is not None:
            raise serializers.ValidationError(
                {"office_code": "Student accounts are not assigned to an office."}
            )

        attrs["office_code"] = office_code
        attrs["student"] = linked_student(attrs["role"], attrs.get("student_id"), current=None)
        candidate = User(
            username=attrs["username"],
            email=attrs["email"],
            first_name=attrs["first_name"],
            last_name=attrs["last_name"],
        )
        validate_password(attrs["password"], candidate)
        return attrs

    def create(self, validated_data):
        office_code = validated_data.pop("office_code")
        validated_data.pop("student_id", None)
        student = validated_data.pop("student")
        password = validated_data.pop("password")
        office = None
        if office_code is not None:
            office = Office.objects.get(office_code=office_code)
        user = User(assigned_office=office, student_record=student, **validated_data)
        user.set_password(password)
        user.save()
        return user


def linked_student(role: str, student_id: str | None, current: User | None) -> Student | None:
    student_id = student_id or None
    if role != User.Role.STUDENT:
        return None
    if student_id is None:
        return None
    from integrations.registrar import STUDENT_ID_PATTERN_TEXT

    if not re.fullmatch(STUDENT_ID_PATTERN_TEXT, student_id):
        raise serializers.ValidationError({"student_id": "Student ID has an invalid format."})
    student = Student.objects.filter(student_id=student_id).first()
    if student is None:
        raise serializers.ValidationError({"student_id": "That student ID is not in the masterlist."})
    taken = User.objects.filter(student_record=student)
    if current is not None:
        taken = taken.exclude(pk=current.pk)
    if taken.exists():
        raise serializers.ValidationError({"student_id": "That student record is already linked to an account."})
    return student


class UpdateAssignmentSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=User.Role.choices)
    office_code = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    student_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def validate(self, attrs):
        office_code = attrs.get("office_code") or None
        if office_code is not None and office_code not in Office.Code.values:
            raise serializers.ValidationError({"office_code": "Unknown office."})
        role = attrs["role"]
        if role == User.Role.STAFF and office_code is None:
            raise serializers.ValidationError(
                {"office_code": "Staff accounts must be assigned to one office."}
            )
        if role == User.Role.STUDENT and office_code is not None:
            raise serializers.ValidationError(
                {"office_code": "Student accounts are not assigned to an office."}
            )
        attrs["office_code"] = office_code
        attrs["student"] = linked_student(role, attrs.get("student_id"), self.context["user"])
        return attrs

    def save(self, **kwargs):
        user = self.context["user"]
        office_code = self.validated_data["office_code"]
        user.role = self.validated_data["role"]
        user.assigned_office = Office.objects.get(office_code=office_code) if office_code else None
        user.student_record = self.validated_data["student"]
        user.save(update_fields=["role", "assigned_office", "student_record"])
        return user
