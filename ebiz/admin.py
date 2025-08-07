from django.contrib import admin

from ebiz.models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    autocomplete_fields = ["user"]
    list_display = ["user", "name", "email", "phone"]
    list_select_related = True
    ordering = ["-created_at"]
    search_fields = ["name", "email", "user__name", "user__email", "phone"]
