from django.db import models
from django.contrib.auth.models import BaseUserManager, AbstractBaseUser
from softdelete.models import SoftDeleteManager, SoftDeleteObject

from bizzi.models import TimestampModel, UUIDModel


class UserManager(SoftDeleteManager, BaseUserManager):
    def create_user(self, email, password=None, **kwargs):
        if not email:
            raise ValueError("Users must have an email address")

        breakpoint()

        user = self.model(email=self.normalize_email(email))
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None):
        user = self.create_user(email, password=password)
        user.is_staff = True
        user.is_superuser = True
        user.save(using=self._db)
        return user

    async def acreate_user(self, email, password=None, **kwargs):
        if not email:
            raise ValueError("Users must have an email address")

        user = self.model(email=self.normalize_email(email))
        user.set_password(password)
        await user.asave(using=self._db)
        return user

    async def acreate_superuser(self, email, password=None):
        user = self.create_user(email, password=password)
        user.is_staff = True
        user.is_superuser = True
        await user.save(using=self._db)
        return user


class User(SoftDeleteObject, TimestampModel, UUIDModel, AbstractBaseUser):  # pyright: ignore
    objects = UserManager()

    email = models.EmailField(verbose_name="email address", max_length=255, unique=True)

    name = models.CharField(max_length=100, null=True, blank=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)

    USERNAME_FIELD = "email"

    def __str__(self):
        return str(self.email)

    def has_perm(self, perm, obj=None):
        "Does the user have a specific permission?"
        # Simplest possible answer: Yes, always
        return True

    def has_module_perms(self, app_label):
        # TODO: enable per-app subscriptions
        return True
