from django.contrib import admin

from users.models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    exclude = ["password"]
    list_display = ["id", "email", "name", "is_active"]
    search_fields = ["id", "email", "first_name", "last_name"]
    readonly_fields = ["created_at", "updated_at", "uuid"]
