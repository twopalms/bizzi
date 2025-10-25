from autoslug import AutoSlugField
from django.db import models
from phonenumber_field.modelfields import PhoneNumberField
from softdelete.models import SoftDeleteObject

from bizzi.models import TimestampModel, UUIDModel
from users.models import User


class PhoneFieldModelMixin(models.Model):
    phone = PhoneNumberField(null=True, blank=True)

    class Meta:
        abstract = True

    @property
    def phone_fmt(self) -> str | None:
        if self.phone:
            return self.phone.as_national

    @property
    def phone_raw(self) -> str | None:
        if self.phone:
            return str(self.phone)


class Profile(SoftDeleteObject, TimestampModel, UUIDModel, PhoneFieldModelMixin):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="profiles")
    slug = AutoSlugField(populate_from="name", unique=True, editable=True)

    public = models.BooleanField(default=False)

    name = models.CharField(max_length=100, null=True, blank=True)
    company = models.CharField(max_length=100, null=True, blank=True)
    job_title = models.CharField(max_length=100, null=True, blank=True)
    email = models.EmailField(max_length=100, null=True, blank=True)
    website = models.URLField(max_length=500, null=True, blank=True)
    picture = models.ImageField(null=True, blank=True, upload_to="profile_pictures")
    bio = models.TextField(max_length=1000, null=True, blank=True)
    location = models.CharField(max_length=100, null=True, blank=True)

    class Meta:  # pyright: ignore
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} / {self.company} [id: {self.pk}]"


class ProfileLink(SoftDeleteObject, TimestampModel, UUIDModel):  # pyright: ignore
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="links")

    name = models.CharField(max_length=100)
    url = models.URLField(max_length=300)
    order = models.PositiveSmallIntegerField(default=0)


class Card(SoftDeleteObject, TimestampModel, UUIDModel, PhoneFieldModelMixin):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="cards")
    slug = AutoSlugField(populate_from="name", unique=True, editable=True)

    public = models.BooleanField(default=False)

    name = models.CharField(max_length=100, null=True, blank=True)
    company = models.CharField(max_length=100, null=True, blank=True)
    job_title = models.CharField(max_length=100, null=True, blank=True)
    email = models.EmailField(max_length=100, null=True, blank=True)
    website = models.URLField(max_length=500, null=True, blank=True)
    picture = models.ImageField(null=True, blank=True, upload_to="card_pictures")
    bio = models.TextField(max_length=1000, null=True, blank=True)

    # TODO: add improved address/geography support
    location = models.CharField(max_length=100, null=True, blank=True)

    class Meta:  # pyright: ignore
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} / {self.company} [id: {self.pk}]"

    async def adelete(self, *args, **kwargs):
        """
        Prevent deleted cards from keeping slugs after deletion. We cannot
        easily set slugs to null, but setting them back to the UUID should
        suffice. They will not be discoverable via the API either way, but
        this allows new cards to use slugs from deleted cards.
        """
        ret = await super().adelete(*args, **kwargs)
        self.slug = self.uuid
        await self.asave()
        return ret


class CardLink(SoftDeleteObject, TimestampModel, UUIDModel):  # pyright: ignore
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name="links")

    name = models.CharField(max_length=100)
    url = models.URLField(max_length=300)
    order = models.PositiveSmallIntegerField(default=0)


class Contact(SoftDeleteObject, TimestampModel, UUIDModel, PhoneFieldModelMixin):  # pyright: ignore
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name="contacts")

    name = models.CharField(max_length=100)
    email = models.EmailField(max_length=100, null=True, blank=True)

    job_title = models.CharField(max_length=100, null=True, blank=True)
    company = models.CharField(max_length=100, null=True, blank=True)

    message = models.TextField(max_length=500, null=True, blank=True)
