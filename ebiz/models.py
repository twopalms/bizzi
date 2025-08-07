from django.db import models
from phonenumber_field.modelfields import PhoneNumberField
from softdelete.models import SoftDeleteObject

from bizzi.models import TimestampModel, UUIDModel
from users.models import User


class Profile(SoftDeleteObject, TimestampModel, UUIDModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="profiles")
    slug = models.SlugField(unique=True, null=True, blank=True)

    public = models.BooleanField(default=True)

    # TODO: add dynamic fields
    company = models.CharField(max_length=100, null=True, blank=True)
    name = models.CharField(max_length=100, null=True, blank=True)
    job_title = models.CharField(max_length=100, null=True, blank=True)
    email = models.EmailField(max_length=100, null=True, blank=True)
    phone = PhoneNumberField(null=True, blank=True)
    website = models.URLField(max_length=500, null=True, blank=True)
    picture = models.ImageField(null=True, blank=True, upload_to="profile_pictures")

    @property
    def phone_fmt(self) -> str:
        return self.phone.as_national

    @property
    def phone_raw(self) -> str:
        return str(self.phone)
