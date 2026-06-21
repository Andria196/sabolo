from django.contrib import admin

from .models import Member


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ("user", "phone_number", "membership_date", "is_active_member")
    search_fields = ("user__username", "user__email")
