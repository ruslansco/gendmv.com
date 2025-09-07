from django.db.models.query import QuerySet

from .models import User
import django_filters


class BaseUserFilter(django_filters.FilterSet):
    class Meta:
        model = User
        fields = ("id", "email")

def user_get_login_data(*, user: User):
    return {
        "id": user.id,
        "email": user.email,
        "is_active": user.is_active,
        "is_superuser": user.is_superuser,
    }


def user_list(*, filters=None) -> QuerySet[User]:
    filters = filters or {}

    qs = User.objects.all()

    return BaseUserFilter(filters, qs).qs
