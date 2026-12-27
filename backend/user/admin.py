from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model

User = get_user_model()

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    # People sign in by email and username is usually empty, which Django's own
    # username form field can't handle, so username is left out of every form here.
    ordering = ('email',)
    list_display = ('email', 'first_name', 'last_name', 'is_banned', 'is_staff')
    list_filter = ('is_banned', 'is_staff')
    search_fields = ('email', 'first_name', 'last_name')
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name")}),
        ("Moderation", {"fields": ("is_banned",)}),
        *(f for f in UserAdmin.fieldsets if f[0] is not None and "email" not in f[1]["fields"]),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "usable_password", "password1", "password2")}),
    )
