from django.urls import path
from interactions.views.admin.report_view import (
    report_list, report_detail, resolve_report, dismiss_report
)

app_name = 'interactions_admin'

urlpatterns = [
    # Report management
    path('reports/', report_list, name='report_list'),
    path('reports/<int:report_id>/', report_detail, name='report_detail'),
    path('reports/<int:report_id>/resolve/', resolve_report, name='resolve_report'),
    path('reports/<int:report_id>/dismiss/', dismiss_report, name='dismiss_report'),
]
