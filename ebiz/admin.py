from django.contrib import admin

from ebiz.models import Card, CardLink, Contact


class CardLinkInline(admin.TabularInline):
    model = CardLink
    extra = 0


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    autocomplete_fields = ["user"]
    inlines = [CardLinkInline]
    list_display = ["user", "name", "email", "phone"]
    list_select_related = True
    ordering = ["-created_at"]
    search_fields = ["name", "email", "phone", "user__name", "user__email"]


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    autocomplete_fields = ["card"]
    list_display = ["card", "name", "email", "phone"]
    list_select_related = True
    ordering = ["-created_at"]
    search_fields = ["name", "email", "phone", "job_title", "company", "message"]
