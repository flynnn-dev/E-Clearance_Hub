from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.validation import reject_unexpected_fields
from integrations.holidays import MAX_YEAR, MIN_YEAR, fetch_public_holidays

HOLIDAY_PARAMS = {"year"}


class PublicHolidayListView(APIView):
    """Return Philippine public holidays for a requested year from Nager.Date."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        rejected = reject_unexpected_fields(request.query_params, HOLIDAY_PARAMS)
        if rejected is not None:
            return rejected

        raw_year = request.query_params.get("year", "").strip()
        if raw_year == "":
            year = timezone.localdate().year
        elif not raw_year.isdigit():
            return Response({"detail": "Year must be a four-digit whole number."}, status=400)
        else:
            year = int(raw_year)
            if year < MIN_YEAR or year > MAX_YEAR:
                return Response(
                    {"detail": f"Year must be between {MIN_YEAR} and {MAX_YEAR}."},
                    status=400,
                )

        holidays, available, warning = fetch_public_holidays(year)
        return Response(
            {
                "year": year,
                "country": "PH",
                "available": available,
                "warning": warning,
                "holidays": holidays,
            }
        )
