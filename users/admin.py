from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm

from .models import User


class UserCreationAdminForm(AdminUserCreationForm):
    class Meta:
        model = User
        fields = ("email", "name", "surname")


class UserChangeAdminForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form = UserCreationAdminForm
    form = UserChangeAdminForm
    list_display = ("email", "name", "surname", "is_staff")
    search_fields = ("email", "name", "surname")
    ordering = ("id",)
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (None, {"fields": ("name", "surname", "avatar", "phone", "github_url", "about")}),
        (None, {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
    )
    add_fieldsets = (
        (
            None,
            {"fields": ("email", "name", "surname", "usable_password", "password1", "password2")},
        ),
    )
