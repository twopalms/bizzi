from datetime import datetime
from dataclasses import make_dataclass

from allauth.account import app_settings as account_settings
from allauth.account.models import EmailAddress
from allauth.account.utils import user_display, user_username
from allauth.headless.adapter import DefaultHeadlessAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter


class BizziHeadlessAdapter(DefaultHeadlessAdapter):
    def get_user_dataclass(self):
        dc = super().get_user_dataclass()
        return make_dataclass("User", fields=[("created_at", datetime)], bases=(dc,))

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
                "created_at": user.created_at,
            }
        )

        return UserDc(**kwargs)


class BizziSocialAccountAdapter(DefaultSocialAccountAdapter):
    def pre_social_login(self, request, sociallogin):
        """
        Link an account that was previously signed in with user/password to a social login.

        The email account must be verified.
        """
        # TODO:
        # - gracefully handle unverified accounts
        # - or just ignore verification for now: https://stackoverflow.com/a/48252103/31908052

        # social account already exists, so this is just a login
        if sociallogin.is_existing:
            return

        # some social logins don't have an email address
        if not sociallogin.email_addresses:
            return

        # find the first verified email that we get from this sociallogin
        verified_email = None
        for email in sociallogin.email_addresses:
            if email.verified:
                verified_email = email
                break

        # no verified emails found, nothing more to do
        if not verified_email:
            return

        # check if given email address already exists as a verified email on
        # an existing user's account
        try:
            existing_email = EmailAddress.objects.get(
                email__iexact=verified_email.email, verified=True
            )
        except EmailAddress.DoesNotExist:
            return

        # if it does, connect this new social login to the existing user
        sociallogin.connect(request, existing_email.user)
