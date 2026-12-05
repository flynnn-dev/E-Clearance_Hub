from rest_framework import serializers

from accounts.models import User
from offices.models import Office


class OfficeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Office
        fields = ["id", "office_name", "office_code", "description"]


class OfficeStaffSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "full_name"]

    def get_full_name(self, user: User) -> str:
        name = f"{user.first_name} {user.last_name}".strip()
        return name or user.username


class OfficeWithStaffSerializer(OfficeSerializer):
    staff = OfficeStaffSerializer(source="staff_members", many=True, read_only=True)

    class Meta(OfficeSerializer.Meta):
        fields = [*OfficeSerializer.Meta.fields, "staff"]
