from allauth.account import app_settings as account_settings
from allauth.account.models import EmailAddress
from allauth.account.utils import user_display, user_username
from allauth.headless.adapter import DefaultHeadlessAdapter


class BizziHeadlessAdapter(DefaultHeadlessAdapter):
    def user_as_dataclass(self, user):
        UserDc = self.get_user_dataclass()
        kwargs = {}

        if not user.uuid:
            id_dc = None
        else:
            id_dc = str(user.uuid)

        if account_settings.USER_MODEL_USERNAME_FIELD:
            kwargs["username"] = user_username(user)

        if user.uuid:
            email = EmailAddress.objects.get_primary_email(user)  # pyright: ignore

        else:
            email = None

        kwargs.update(
            {
                "id": id_dc,
                "email": email if email else None,
                "display": user_display(user),
                "has_usable_password": user.has_usable_password(),
            }
        )

        return UserDc(**kwargs)
