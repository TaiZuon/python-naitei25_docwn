from django.shortcuts import render
from novels.models import Chapter, Novel
from django.utils.translation import gettext as _
from accounts.models import User
from constants import (
    ApprovalStatus,
    UserRole,
)
from common.decorators import website_admin_required
from novels.fake_data import getNewNovels, top_novels_this_month, new_novels,authors

@website_admin_required
def Admin(request):
    total_users = User.objects.filter(role = UserRole.USER.value).count()
    total_novels = Novel.objects.count()

    approved_novels = Novel.objects.filter(approval_status=ApprovalStatus.PENDING.value).count()
    unapproved_chapters = Chapter.objects.filter(approved=False).count()
    total_requests = approved_novels + unapproved_chapters
    
    context = {
        'total_users': total_users,
        'total_novels': total_novels,
        'total_requests': total_requests,
        'approved_novels': approved_novels,
        'unapproved_chapters': unapproved_chapters,
    }
    return render(request, 'admin/pages/home_admin.html', context)

@website_admin_required
def Dashboard(request):
    labels, data = getNewNovels()
    
    # Get real data from database instead of fake data
    from django.db.models import Count
    from datetime import datetime, timedelta
    
    # Top novels this month by view count
    current_month = datetime.now().replace(day=1)
    top_novels = Novel.objects.filter(
        approval_status=ApprovalStatus.APPROVED.value,
        created_at__gte=current_month
    ).order_by('-view_count')[:5]
    
    # New novels (recently created)
    new_novels = Novel.objects.filter(
        approval_status=ApprovalStatus.APPROVED.value
    ).order_by('-created_at')[:5]
    
    # Top authors by novel count and total views
    from django.db.models import Sum
    top_authors = Novel.objects.filter(
        approval_status=ApprovalStatus.APPROVED.value,
        author__isnull=False
    ).values('author__name').annotate(
        total_novels=Count('id'),
        total_views=Sum('view_count')
    ).order_by('-total_views')[:5]
    
    return render(request, 'admin/pages/dashboard_admin.html', {
        'labels': labels,
        'data': data,
        'top_novels': top_novels,
        'new_novels': new_novels,
        'top_authors': top_authors,
    })
