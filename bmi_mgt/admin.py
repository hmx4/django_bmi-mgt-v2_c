"""Django Admin 設定。"""

from django.contrib import admin
from .models import BMIRecord


@admin.register(BMIRecord)
class BMIRecordAdmin(admin.ModelAdmin):
    """BMIRecord 在後台的顯示與查詢設定。"""

    list_display = ('id', 'measured_at', 'height_cm', 'weight_kg', 'bmi_value')
    list_filter = ('measured_at',)
    search_fields = ('id',)
    ordering = ('-measured_at',)
