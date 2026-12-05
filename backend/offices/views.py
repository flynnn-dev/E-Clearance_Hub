from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from offices.models import Office
from offices.serializers import OfficeWithStaffSerializer


class OfficeListView(APIView):
    """Return the offices this signed-in user is allowed to see.

    Administrators see every office. Staff see only their assigned office.
    Students do not manage office records.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.role == User.Role.ADMIN:
            offices = Office.objects.prefetch_related("staff_members")
        elif user.role == User.Role.STAFF:
            if user.assigned_office_id is None:
                return Response(
                    {"detail": "Your account is not assigned to an office."},
                    status=403,
                )
            offices = Office.objects.prefetch_related("staff_members").filter(pk=user.assigned_office_id)
        else:
            return Response(
                {"detail": "You do not have access to office records."},
                status=403,
            )

        return Response(OfficeWithStaffSerializer(offices, many=True).data)
