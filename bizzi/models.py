from uuid import uuid4

from django.db import models


class UUIDModel(models.Model):
    uuid = models.UUIDField(default=uuid4, unique=True)

    class Meta:
        abstract = True


class TimestampModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
