from django.shortcuts import render
from novels.models import Chapter, Novel
from django.utils.translation import gettext as _
from accounts.models import User
from constants import (
    ApprovalStatus,
    UserRole,
)
from common.decorators import website_admin_required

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
    # Get real statistical data from database
    from django.db.models import Count, Sum
    from datetime import datetime, timedelta
    from accounts.models import User
    
    # Get registration statistics for the last 30 days
    today = datetime.now().date()
    labels = []
    user_data = []
    novel_data = []
    
    for i in range(29, -1, -1):
        day = today - timedelta(days=i)
        labels.append(day.strftime("%d/%m"))
        
        # Count users registered on this day
        users_count = User.objects.filter(
            role=UserRole.USER.value,
            date_joined__date=day
        ).count()
        user_data.append(users_count)
        
        # Count novels created on this day
        novels_count = Novel.objects.filter(
            created_at__date=day,
            approval_status=ApprovalStatus.APPROVED.value
        ).count()
        novel_data.append(novels_count)
    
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
    top_authors = Novel.objects.filter(
        approval_status=ApprovalStatus.APPROVED.value,
        author__isnull=False
    ).values('author__name').annotate(
        total_novels=Count('id'),
        total_views=Sum('view_count')
    ).order_by('-total_views')[:5]
    
    # Calculate statistics
    total_users_this_month = User.objects.filter(
        role=UserRole.USER.value,
        date_joined__gte=current_month
    ).count()
    
    total_novels_this_month = Novel.objects.filter(
        approval_status=ApprovalStatus.APPROVED.value,
        created_at__gte=current_month
    ).count()
    
    return render(request, 'admin/pages/dashboard_admin.html', {
        'labels': labels,
        'user_data': user_data,
        'novel_data': novel_data,
        'top_novels': top_novels,
        'new_novels': new_novels,
        'top_authors': top_authors,
        'total_users_this_month': total_users_this_month,
        'total_novels_this_month': total_novels_this_month,
    })
