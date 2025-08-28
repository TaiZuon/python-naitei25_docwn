# interactions/views/admin/report_view.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.views.decorators.http import require_http_methods, require_POST
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.urls import reverse

from interactions.models import Report
from interactions.services import ReportService, NotificationService
from common.decorators import website_admin_required
from constants import ReportStatusChoices, DEFAULT_PAGE_NUMBER, NotificationTypeChoices

# Define page size
DEFAULT_PAGE_SIZE = 20


@website_admin_required
def report_list(request):
    """Danh sách báo cáo"""
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    page = request.GET.get('page', DEFAULT_PAGE_NUMBER)
    
    reports = Report.objects.select_related(
        'user', 'comment__user', 'review__user', 'resolved_by'
    ).all()
    
    # Filter by status
    if status_filter:
        reports = reports.filter(status=status_filter)
    
    # Search functionality
    if search_query:
        reports = reports.filter(
            Q(user__username__icontains=search_query) |
            Q(comment__content__icontains=search_query) |
            Q(review__content__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(reports, DEFAULT_PAGE_SIZE)
    page_obj = paginator.get_page(page)
    
    context = {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'search_query': search_query,
        'status_choices': ReportStatusChoices.CHOICES,
        'total_reports': reports.count(),
        'pending_count': Report.objects.filter(status=ReportStatusChoices.PENDING).count(),
        'resolved_count': Report.objects.filter(status=ReportStatusChoices.RESOLVED).count(),
    }
    
    return render(request, 'admin/reports/report_list.html', context)


@website_admin_required
def report_detail(request, report_id):
    """Chi tiết báo cáo"""
    report = get_object_or_404(
        Report.objects.select_related(
            'user', 'comment__user', 'review__user', 'resolved_by'
        ),
        id=report_id
    )
    
    context = {
        'report': report,
    }
    
    return render(request, 'admin/reports/report_detail.html', context)


@require_POST
@website_admin_required
def resolve_report(request, report_id):
    """Phê duyệt báo cáo (xóa nội dung bị báo cáo)"""
    report = get_object_or_404(Report, id=report_id)
    
    if report.status != ReportStatusChoices.PENDING:
        messages.error(request, _("Báo cáo này đã được xử lý."))
        return redirect('/admin/reports/{}/'.format(report.id))
    
    try:
        # Get all reporters before deleting reports
        if report.comment:
            related_reports = Report.objects.filter(comment=report.comment)
        elif report.review:
            related_reports = Report.objects.filter(review=report.review)
        else:
            messages.error(request, _("Không tìm thấy nội dung để xóa."))
            return redirect('/admin/reports/{}/'.format(report.id))
        
        # Collect unique reporters
        reporters = set()
        for r in related_reports:
            if r.user:
                reporters.add(r.user)
        
        # Get novel and content info BEFORE deleting anything
        novel = None
        content_owner = None
        content_info = ""
        content_type = ""
        
        if report.comment:
            comment = report.comment
            novel = comment.novel
            content_owner = comment.user
            content_info = f"bình luận trong '{comment.novel.name}'"
            content_type = "bình luận"
            print(f"DEBUG: Comment novel: {novel}")
            print(f"DEBUG: Comment novel name: {novel.name}")
            print(f"DEBUG: Comment novel slug: {novel.slug}")
        elif report.review:
            review = report.review
            novel = review.novel
            content_owner = review.user
            content_info = f"đánh giá cho '{review.novel.name}'"
            content_type = "đánh giá"
            print(f"DEBUG: Review novel: {novel}")
            print(f"DEBUG: Review novel name: {novel.name}")
            print(f"DEBUG: Review novel slug: {novel.slug}")
        
        # Generate redirect URL before deletion
        redirect_url = None
        if novel and hasattr(novel, 'slug') and novel.slug:
            try:
                redirect_url = reverse('novels:novel_detail', kwargs={'novel_slug': novel.slug})
                print(f"DEBUG: Generated redirect URL: {redirect_url}")
            except Exception as e:
                print(f"Error creating redirect URL: {e}")
                redirect_url = None
        else:
            print(f"DEBUG: Novel is None or has no slug. Novel: {novel}")
            if novel:
                print(f"DEBUG: Novel slug: {getattr(novel, 'slug', 'NO_SLUG')}")
            redirect_url = None
        
        # Delete the reported content
        if report.comment:
            comment = report.comment
            
            # First, delete all child comments (replies) recursively
            def delete_comment_and_replies(comment_obj):
                # Get all replies
                replies = comment_obj.replies.all()
                for reply in replies:
                    delete_comment_and_replies(reply)  # Recursive deletion
                # Delete the comment itself
                comment_obj.delete()
            
            # Delete all related reports for this comment first
            Report.objects.filter(comment=comment).delete()
            
            # Now delete the comment and its replies
            delete_comment_and_replies(comment)
            
        elif report.review:
            review = report.review
            
            # Delete all related reports for this review first
            Report.objects.filter(review=review).delete()
            # Then delete the review
            review.delete()
        
        # Send notification to content owner
        if content_owner:
            NotificationService.create_notification(
                user=content_owner,
                title=_("Nội dung của bạn đã bị xóa"),
                content=_("Nội dung của bạn ({}) đã bị xóa do vi phạm quy định cộng đồng. Lý do: {}").format(
                    content_info, 
                    report.get_reason_display()
                ),
                notification_type=NotificationTypeChoices.SYSTEM,
                redirect_url=redirect_url
            )
        
        # Send notification to all reporters
        for reporter in reporters:
            if reporter != content_owner:  # Don't send to content owner twice
                NotificationService.create_notification(
                    user=reporter,
                    title=_("Báo cáo của bạn đã được xử lý"),
                    content=_("Báo cáo của bạn về {} đã được phê duyệt. Nội dung vi phạm đã được xóa. Cảm ơn bạn đã giúp duy trì môi trường cộng đồng tích cực.").format(
                        content_info
                    ),
                    notification_type=NotificationTypeChoices.SYSTEM,
                    redirect_url=redirect_url
                )
        
        # Note: The report itself was already deleted above with related reports
        messages.success(request, _("Đã phê duyệt báo cáo và xóa %s.") % content_type)
        
    except Exception as e:
        messages.error(request, _("Có lỗi xảy ra khi xử lý báo cáo: %s") % str(e))
        return redirect('/admin/reports/{}/'.format(report.id))
    
    return redirect('/admin/reports/')


@require_POST
@website_admin_required
def dismiss_report(request, report_id):
    """Bỏ qua báo cáo (giữ nguyên nội dung và đánh dấu đã xử lý)"""
    report = get_object_or_404(Report, id=report_id)
    
    if report.status != ReportStatusChoices.PENDING:
        messages.error(request, _("Báo cáo này đã được xử lý."))
        return redirect('/admin/reports/{}/'.format(report.id))
    
    try:
        # Get novel and content info first
        novel = None
        content_info = ""
        
        if report.comment:
            novel = report.comment.novel
            content_info = f"bình luận trong '{report.comment.novel.name}'"
            related_reports = Report.objects.filter(comment=report.comment, status=ReportStatusChoices.PENDING)
        elif report.review:
            novel = report.review.novel
            content_info = f"đánh giá cho '{report.review.novel.name}'"
            related_reports = Report.objects.filter(review=report.review, status=ReportStatusChoices.PENDING)
        else:
            content_info = "nội dung"
            related_reports = [report]
        
        # Generate redirect URL
        redirect_url = None
        if novel and hasattr(novel, 'slug') and novel.slug:
            try:
                redirect_url = reverse('novels:novel_detail', kwargs={'novel_slug': novel.slug})
                print(f"DEBUG DISMISS: Generated redirect URL: {redirect_url}")
            except Exception as e:
                print(f"Error creating redirect URL for dismiss: {e}")
                redirect_url = None
        else:
            print(f"DEBUG DISMISS: Novel is None or has no slug. Novel: {novel}")
            if novel:
                print(f"DEBUG DISMISS: Novel slug: {getattr(novel, 'slug', 'NO_SLUG')}")
            redirect_url = None
        
        # Collect unique reporters before updating reports
        reporters = set()
        for r in related_reports:
            if r.user:
                reporters.add(r.user)
        
        # Update all related pending reports status to resolved
        related_reports.update(
            status=ReportStatusChoices.RESOLVED,
            resolved_by=request.user,
            resolved_at=timezone.now()
        )
        
        # Send notification to all reporters
        for reporter in reporters:
            NotificationService.create_notification(
                user=reporter,
                title=_("Báo cáo của bạn đã được xem xét"),
                content=_("Báo cáo của bạn về {} đã được xem xét. Sau khi đánh giá, chúng tôi quyết định giữ nguyên nội dung này. Cảm ơn bạn đã quan tâm đến chất lượng cộng đồng.").format(
                    content_info
                ),
                notification_type=NotificationTypeChoices.SYSTEM,
                redirect_url=redirect_url
            )
        
        messages.success(request, _("Đã bỏ qua báo cáo."))
        
    except Exception as e:
        messages.error(request, _("Có lỗi xảy ra khi xử lý báo cáo: %s") % str(e))
    
    return redirect('/admin/reports/')
