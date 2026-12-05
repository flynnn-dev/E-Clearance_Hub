from rest_framework import serializers

from students.models import Student


class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = [
            "id",
            "student_id",
            "full_name",
            "program",
            "year_level",
            "email",
            "enrollment_status",
            "source",
        ]


class StudentLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = ["id", "student_id", "full_name"]
