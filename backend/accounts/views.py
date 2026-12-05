from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsAdmin
from audit.models import AuditLog
from audit.services import record_event
from accounts.serializers import (
    AccountSerializer,
    CreateAccountSerializer,
    LoginSerializer,
    UpdateAssignmentSerializer,
)
from accounts.validation import USERNAME_PATTERN, reject_unexpected_fields

LOGIN_FIELDS = {"username", "password"}
CREATE_ACCOUNT_FIELDS = {
    "username",
    "email",
    "password",
    "first_name",
    "last_name",
    "role",
    "office_code",
    "student_id",
}
ASSIGNMENT_FIELDS = {"role", "office_code", "student_id"}


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def login_view(request):
    """Check a username and password, then return a token for later requests."""
    rejected = reject_unexpected_fields(request.data, LOGIN_FIELDS)
    if rejected is not None:
        return rejected

    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    username = serializer.validated_data["username"]
    password = serializer.validated_data["password"]

    if not USERNAME_PATTERN.fullmatch(username):
        record_event(
            action=AuditLog.Action.LOGIN_FAILED,
            target="rejected",
            detail="Sign-in was rejected.",
        )
        return Response({"detail": "Enter a valid username."}, status=400)

    user = authenticate(request, username=username, password=password)
    if user is None:
        record_event(
            action=AuditLog.Action.LOGIN_FAILED,
            actor_username=username,
            target=username,
            detail="Sign-in was rejected.",
        )
        return Response({"detail": "Invalid username or password."}, status=401)

    token, _created = Token.objects.get_or_create(user=user)
    record_event(
        action=AuditLog.Action.LOGIN,
        actor=user,
        target=user.username,
        detail="Signed in.",
    )
    return Response(
        {
            "token": token.key,
            "user": AccountSerializer(user).data,
        }
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """Remove this account's API token so the old token stops working."""
    record_event(
        action=AuditLog.Action.LOGOUT,
        actor=request.user,
        target=request.user.username,
        detail="Signed out.",
    )
    Token.objects.filter(user=request.user).delete()
    return Response(status=204)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me_view(request):
    """Return the account that owns the token on this request."""
    return Response(AccountSerializer(request.user).data)


class UserListCreateView(APIView):
    """Administrators can list accounts and create staff or student accounts."""

    permission_classes = [IsAdmin]

    def get(self, request):
        users = User.objects.select_related("assigned_office", "student_record").order_by("username")
        return Response(AccountSerializer(users, many=True).data)

    def post(self, request):
        rejected = reject_unexpected_fields(request.data, CREATE_ACCOUNT_FIELDS)
        if rejected is not None:
            return rejected

        serializer = CreateAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(AccountSerializer(user).data, status=201)


class UserAssignmentView(APIView):
    """Change an account's role, office, or linked student record."""

    permission_classes = [IsAdmin]

    def patch(self, request, pk):
        rejected = reject_unexpected_fields(request.data, ASSIGNMENT_FIELDS)
        if rejected is not None:
            return rejected
        user = User.objects.filter(pk=pk).first()
        if user is None:
            return Response({"detail": "Account not found."}, status=404)
        if user.pk == request.user.pk:
            return Response({"detail": "You cannot change your own role."}, status=400)
        serializer = UpdateAssignmentSerializer(data=request.data, context={"user": user})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        user.refresh_from_db()
        return Response(AccountSerializer(user).data)
