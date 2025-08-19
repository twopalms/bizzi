from django.contrib import admin

from ebiz.models import Contact, Profile, ProfileLink


class ProfileLinkInline(admin.TabularInline):
    model = ProfileLink
    extra = 0


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    autocomplete_fields = ["user"]
    inlines = [ProfileLinkInline]
    list_display = ["user", "name", "email", "phone"]
    list_select_related = True
    ordering = ["-created_at"]
    search_fields = ["name", "email", "phone", "user__name", "user__email"]


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    autocomplete_fields = ["profile"]
    list_display = ["profile", "name", "email", "phone"]
    list_select_related = True
    ordering = ["-created_at"]
    search_fields = ["name", "email", "phone", "job_title", "company", "message"]
