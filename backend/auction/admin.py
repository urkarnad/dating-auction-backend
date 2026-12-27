from django.conf import settings
from django.contrib import admin
from django.utils.html import format_html
from backend.user.models import Gender, Year
from .models import Role, Faculty, Major, Lot, Themes, Complaints

admin.site.register(Gender)
admin.site.register(Year)
admin.site.register(Faculty)
admin.site.register(Major)
admin.site.register(Role)
admin.site.register(Lot)
admin.site.register(Themes)


@admin.register(Complaints)
class ComplaintsAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'theme', 'lot_link', 'lot_owner', 'user', 'text')
    list_filter = ('theme', 'created_at')
    search_fields = ('text', 'user__email', 'lot__user__email')
    list_select_related = ('theme', 'user', 'lot__user')
    readonly_fields = ('created_at', 'user', 'theme', 'lot_link', 'lot_owner', 'text')
    fields = readonly_fields

    def has_add_permission(self, request):
        return False

    @admin.display(description='lot')
    def lot_link(self, obj):
        if not obj.lot:
            return '—'
        return format_html(
            '<a href="{}/lots/{}" target="_blank">#{} {} {}</a>',
            settings.FRONTEND_URL, obj.lot_id, obj.lot_id, obj.lot.first_name, obj.lot.last_name,
        )

    @admin.display(description='lot owner')
    def lot_owner(self, obj):
        return obj.lot.user.email if obj.lot else '—'
