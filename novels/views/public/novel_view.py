from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic.edit import CreateView, UpdateView
from django.views.generic import ListView
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.http import Http404, JsonResponse
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from novels.models import Novel, Tag, novel
from novels.models.reading_favorite import Favorite
from novels.services import NovelService
from novels.forms import NovelForm
from django.core.paginator import Paginator
from interactions.services import ReviewService
from interactions.services.notification_service import NotificationService
from constants import (
    ApprovalStatus, ProgressStatus, DATE_FORMAT_DMY, MAX_CHAPTER_LIST,
    MAX_CHAPTER_LIST_PLUS, DATE_FORMAT_DMYHI, SEARCH_RESULTS_LIMIT,
    MAX_TRUNCATED_REJECTED_REASON_LENGTH, PAGINATION_PAGE_RANGE,
    SUMMARY_TRUNCATE_WORDS, DEFAULT_RATING_AVERAGE, MIN_RATE, MAX_RATE,
    MAX_LENGTH_REVIEW_CONTENT, NOVEL_PER_PAGE, DEFAULT_PAGE_NUMBER,
    NotificationTypeChoices, UserRole
)
from common.decorators import require_active_novel
from novels.services.novel_service import FavoriteService, get_liked_novels
from interactions.services.notification_service import NotificationService
from common.utils import send_notification_to_user
from asgiref.sync import async_to_sync
from accounts.models.user import User

@require_active_novel
def novel_detail(request, novel_slug):
    """Novel detail page using service"""
    novel_data = NovelService.get_novel_detail(novel_slug, request.user)

    if not novel_data:
        return redirect("novels:home")
    novel = get_object_or_404(Novel, slug=novel_slug)
    
    # Note: View count is only incremented when users read chapters, not on detail page view
    
    is_favorited = False
    if request.user.is_authenticated:
        is_favorited = Favorite.objects.filter(user=request.user, novel=novel).exists()
    
    
    user_has_reviewed = False
    if request.user.is_authenticated:
        user_has_reviewed = ReviewService.has_user_reviewed_novel(request.user, novel_data['novel'])

    context = {
        'is_owner': novel_data['is_owner'],
        'novel_slug': novel_slug,
        'novel': novel_data['novel'],
        "is_favorited": is_favorited,
        'tags': novel_data['tags'],
        'volumes': novel_data['volumes'],
        'can_add_chapter': novel_data['can_add_chapter'],
        'DATE_FORMAT_DMY': DATE_FORMAT_DMY,
        'MAX_CHAPTER_LIST': MAX_CHAPTER_LIST,
        'MAX_CHAPTER_LIST_PLUS': MAX_CHAPTER_LIST_PLUS,
        'rating_stars': range(MIN_RATE + 1, MAX_RATE + 1),
        'user_has_reviewed': user_has_reviewed,
        'MAX_LENGTH_REVIEW_CONTENT': MAX_LENGTH_REVIEW_CONTENT,
        'is_approved': novel_data['novel'].approval_status == ApprovalStatus.APPROVED.value,
    }

    return render(request, "novels/pages/novel_detail.html", context)

class NovelCreateView(LoginRequiredMixin, CreateView):
    """Create new novel view"""
    model = Novel
    form_class = NovelForm
    template_name = "novels/pages/novel_form.html"
    success_url = reverse_lazy("novels:home")
    login_url = reverse_lazy("accounts:login")
    permission_denied_message = _("Bạn cần đăng nhập để tạo tiểu thuyết mới.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = _("Tạo tiểu thuyết mới")
        return context

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        kwargs["request"] = self.request
        return kwargs

    def form_valid(self, form):
        save_as_draft = self.request.POST.get("save_as_draft", False)

        if save_as_draft:
            form.instance.approval_status = ApprovalStatus.DRAFT.value
        else:
            form.instance.approval_status = ApprovalStatus.PENDING.value

        upload_anonymously = form.cleaned_data.get("upload_anonymously", False)
        form.instance.is_anonymous = upload_anonymously
        form.instance.created_by = self.request.user if self.request.user.is_authenticated else None

        response = super().form_valid(form)
        redirect_url = reverse("admin:novel_request_detail", kwargs={"slug": self.object.slug})

        # Handle ManyToMany tags relationship
        tags = form.cleaned_data.get("tags")
        if tags:
            self.object.tags.set(tags)

        if form.instance.approval_status == ApprovalStatus.PENDING.value:
            admins = User.objects.filter(role=UserRole.WEBSITE_ADMIN.value)
            for admin in admins:
                NotificationService.create_notification(
                    user=admin,
                    title=_("Có tiểu thuyết mới cần duyệt"),
                    content=_("Người dùng %(username)s đã đăng tiểu thuyết '%(title)s'.") % {
                        "username": self.request.user.username,
                        "title": self.object.name,
                    },
                    notification_type=NotificationTypeChoices.SYSTEM,
                    redirect_url=redirect_url,
                )

        return response


class NovelUpdateView(LoginRequiredMixin, UpdateView):
    """Update novel view for owners"""
    model = Novel
    form_class = NovelForm
    template_name = "novels/pages/novel_form.html"
    login_url = reverse_lazy("accounts:login")
    permission_denied_message = _("Bạn cần đăng nhập để chỉnh sửa tiểu thuyết.")
    slug_field = 'slug'
    slug_url_kwarg = 'novel_slug'

    def get_object(self, queryset=None):
        """Get the novel object and check permissions"""
        novel = NovelService.get_novel_for_update(
            novel_slug=self.kwargs['novel_slug'],
            user=self.request.user
        )
        
        if not novel:
            messages.error(self.request, _("Tiểu thuyết không tồn tại hoặc bạn không có quyền chỉnh sửa."))
            raise Http404(_("Tiểu thuyết không tồn tại hoặc bạn không có quyền chỉnh sửa."))
        
        return novel

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = _("Chỉnh sửa tiểu thuyết: {title}").format(title=self.object.name)
        context["is_update"] = True
        context["novel"] = self.object  # Add novel to context for template
        return context

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        kwargs["request"] = self.request
        return kwargs

    def form_valid(self, form):
        """Handle form validation and save using service"""
        # Store original values to check for significant changes
        original_name = self.object.name
        original_summary = self.object.summary
        original_other_names = self.object.other_names
        
        success, message = NovelService.update_novel_by_owner(
            novel=self.object,
            form=form,
            user=self.request.user
        )
        
        if success:
            # Check if there were significant changes that should notify favorited users
            has_significant_changes = (
                self.object.name != original_name or
                self.object.summary != original_summary or
                self.object.other_names != original_other_names
            )
            
            if has_significant_changes:
                self.notify_novel_updated(self.object)
            
            messages.success(self.request, message)
            return redirect('novels:novel_detail', novel_slug=self.object.slug)
        else:
            messages.error(self.request, message)
            return self.form_invalid(form)
    
    def notify_novel_updated(self, novel):
        """Notify users who favorited this novel about the update"""
        favorites_qs = Favorite.objects.filter(novel=novel).select_related("user")
        
        for fav in favorites_qs:
            if fav.user != novel.created_by:  # Don't notify the author themselves
                NotificationService.create_notification(
                    user=fav.user,
                    title=_("Tiểu thuyết đã được cập nhật"),
                    content=_("Tiểu thuyết '%(novel)s' mà bạn yêu thích đã được cập nhật.") % {
                        'novel': novel.name
                    },
                    notification_type=NotificationTypeChoices.UPDATE,
                    redirect_url=reverse("novels:novel_detail", kwargs={"novel_slug": novel.slug})
                )

    def get_success_url(self):
        return reverse_lazy('novels:novel_detail', kwargs={'novel_slug': self.object.slug})


class MyNovelsView(LoginRequiredMixin, ListView):
    """User's novels management page with enhanced filtering"""
    template_name = "novels/pages/my_novels.html"
    context_object_name = "page_obj"
    login_url = reverse_lazy("accounts:login")

    def get_queryset(self):
        # Get filter parameters
        status_filter = self.request.GET.get('status')
        search_query = self.request.GET.get('q', '').strip() or None
        tag_slugs = self.request.GET.getlist('tags') or None  
        author = self.request.GET.get('author')
        artist = self.request.GET.get('artist')
        sort_by = self.request.GET.get('sort', 'created')
        page = self.request.GET.get('page', DEFAULT_PAGE_NUMBER)
        
        return NovelService.get_user_novels_paginated(
            user=self.request.user,
            status_filter=status_filter,
            search_query=search_query,
            tag_slugs=tag_slugs,
            author=author,
            artist=artist,
            sort_by=sort_by,
            page=page
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = _("Tiểu thuyết của tôi")
        context["DATE_FORMAT_DMY"] = DATE_FORMAT_DMY
        context["DATE_FORMAT_DMYHI"] = DATE_FORMAT_DMYHI
        
        # Get statistics using service
        stats = NovelService.get_user_novels_with_stats(self.request.user)
        context.update(stats)
        
        # Add novels to context (the template expects 'novels')
        if 'page_obj' in context and context['page_obj']:
            context['novels'] = context['page_obj'].object_list
            context['is_paginated'] = context['page_obj'].has_other_pages()
        else:
            context['novels'] = []
            context['is_paginated'] = False
        
        # Add status constants
        context.update({
            "DRAFT": ApprovalStatus.DRAFT.value,
            "PENDING": ApprovalStatus.PENDING.value,
            "APPROVED": ApprovalStatus.APPROVED.value,
            "REJECTED": ApprovalStatus.REJECTED.value,
            "MAX_TRUNCATED_REJECTED_REASON_LENGTH": MAX_TRUNCATED_REJECTED_REASON_LENGTH,
            "PAGINATION_PAGE_RANGE": PAGINATION_PAGE_RANGE,
            "current_filter": self.request.GET.get('status', 'all')
        })
        
        # Add filter parameters to context
        context.update({
            'search_query': self.request.GET.get('q', '').strip(),
            'tag_slugs': self.request.GET.getlist('tags'),
            'author_selected': self.request.GET.get('author'),
            'artist_selected': self.request.GET.get('artist'),
            'sort_option': self.request.GET.get('sort', 'created'),
        })
        
        # Calculate pagination range
        if 'page_obj' in context and context['page_obj']:
            current_page = context['page_obj'].number
            context["pagination_start"] = current_page - PAGINATION_PAGE_RANGE
            context["pagination_end"] = current_page + PAGINATION_PAGE_RANGE
        
        return context

def novel_upload_rules(request):
    """Static page showing novel upload rules"""
    return render(request, 'novels/pages/novel_upload_rule.html')

def search_novels(request):
    """Search novels using service"""
    query = request.GET.get('q', '').strip()
    tags_selected = request.GET.getlist('tags')
    author = request.GET.get('author', '').strip()
    artist = request.GET.get('artist', '').strip()
    status = request.GET.get('status', '').strip()
    sort = request.GET.get('sort', '').strip()
    page = request.GET.get('page', DEFAULT_PAGE_NUMBER)

    # Start with approved novels only
    novels = Novel.objects.filter(
        approval_status=ApprovalStatus.APPROVED.value,
        deleted_at__isnull=True
    )

    # Apply search query
    if query:
        novels = novels.filter(
            Q(name__icontains=query) |
            Q(summary__icontains=query) |
            Q(author__name__icontains=query) |
            Q(artist__name__icontains=query) |
            Q(other_names__icontains=query) |
            Q(tags__name__icontains=query)
        ).distinct()

    # Apply filters
    if tags_selected:
        for tag_slug in tags_selected:
            novels = novels.filter(tags__slug=tag_slug)
    if author:
        novels = novels.filter(author__name__icontains=author)
    if artist:
        novels = novels.filter(artist__name__icontains=artist)
    if status:
        novels = novels.filter(progress_status=status)
    
    # Apply sorting (improved with more options)
    if sort == 'updated':
        novels = novels.order_by('-updated_at')
    elif sort == 'rating':
        novels = novels.order_by('-rating_avg')
    elif sort == 'name':
        novels = novels.order_by('name')
    elif sort == 'favorites':
        novels = novels.order_by('-favorite_count')
    elif sort == 'views':
        novels = novels.order_by('-view_count')
    elif sort == 'created':
        novels = novels.order_by('-created_at')
    else:
        # Default sort by view count for search results, by created_at for no query
        if query:
            novels = novels.order_by('-view_count')
        else:
            novels = novels.order_by('-created_at')

    novels = novels.select_related('author', 'artist', 'created_by').prefetch_related('tags').distinct()

    # Add pagination
    from django.core.paginator import Paginator
    paginator = Paginator(novels, NOVEL_PER_PAGE - 1)
    page_obj = paginator.get_page(page)

    for novel in page_obj:
        novel.tag_list = list(novel.tags.all())
        novel.rating_display = getattr(novel, 'rating_avg', DEFAULT_RATING_AVERAGE) if hasattr(novel, 'rating_avg') and novel.rating_avg > 0 else DEFAULT_RATING_AVERAGE

    all_tags = Tag.objects.all().order_by('name')

    # Calculate pagination range
    pagination_start = None
    pagination_end = None
    if page_obj:
        current_page = page_obj.number
        pagination_start = current_page - PAGINATION_PAGE_RANGE
        pagination_end = current_page + PAGINATION_PAGE_RANGE

    context = {
        'novels': page_obj.object_list,
        'page_obj': page_obj,
        'is_paginated': page_obj.has_other_pages(),
        'query': query,
        'tags_selected': tags_selected,
        'filter_author': author,
        'filter_artist': artist,
        'filter_status': status,
        'all_tags': all_tags,
        'filter_sort': sort,
        'total_results': paginator.count if page_obj else 0,
        'SUMMARY_TRUNCATE_WORDS': SUMMARY_TRUNCATE_WORDS,
        'DEFAULT_RATING_AVERAGE': DEFAULT_RATING_AVERAGE,
        'PAGINATION_PAGE_RANGE': PAGINATION_PAGE_RANGE,
        'pagination_start': pagination_start,
        'pagination_end': pagination_end,
        # Add ProgressStatus values for the template
        'PROGRESS_ONGOING': ProgressStatus.ONGOING.value,
        'PROGRESS_SUSPEND': ProgressStatus.SUSPEND.value,
        'PROGRESS_COMPLETED': ProgressStatus.COMPLETED.value,
    }
    
    return render(request, 'novels/pages/search_results.html', context)

@login_required
def toggle_like(request, novel_slug):
    novel = get_object_or_404(Novel, slug=novel_slug)
    liked = FavoriteService.toggle_like(request.user, novel)
    
    if request.user != novel.created_by and liked:
        NotificationService.create_notification(
            user=novel.created_by,
            title=_("Tiểu thuyết được yêu thích"),
            content=_(f"Tiểu thuyết { novel.name } của bạn vừa được { request.user.username } yêu thích."),
            notification_type=NotificationTypeChoices.SYSTEM,
            redirect_url=reverse("novels:novel_detail", kwargs={"novel_slug": novel.slug}),
        )
    
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"liked": liked, "count": novel.favorites.count()})
    return redirect('novels:novel_detail', novel_slug=novel.slug)

@login_required
def liked_novels(request):
    """User's liked novels page with filtering support"""
    # Get filter parameters similar to MyNovelsView
    search_query = request.GET.get('q', '').strip() or None
    tag_slugs = request.GET.getlist('tags') or None  
    author = request.GET.get('author')
    artist = request.GET.get('artist')
    sort_by = request.GET.get('sort', 'created')
    page = request.GET.get('page', DEFAULT_PAGE_NUMBER)
    
    # Use the new filtered service function
    from novels.services.novel_service import get_liked_novels_filtered
    page_obj = get_liked_novels_filtered(
        user=request.user,
        search_query=search_query,
        tag_slugs=tag_slugs,
        author=author,
        artist=artist,
        sort_by=sort_by,
        page=page
    )
    
    # Add pagination range calculation
    pagination_start = None
    pagination_end = None
    if page_obj:
        current_page = page_obj.number
        pagination_start = current_page - PAGINATION_PAGE_RANGE
        pagination_end = current_page + PAGINATION_PAGE_RANGE

    context = {
        "page_obj": page_obj,
        "page_title": _("Tiểu thuyết yêu thích"),
        # Add filter parameters to context for template
        'search_query': request.GET.get('q', '').strip(),
        'tag_slugs': request.GET.getlist('tags'),
        'author_selected': request.GET.get('author'),
        'artist_selected': request.GET.get('artist'),
        'sort_option': request.GET.get('sort', 'created'),
        "PAGINATION_PAGE_RANGE": PAGINATION_PAGE_RANGE,
        "pagination_start": pagination_start,
        "pagination_end": pagination_end,
        # Add pagination support
        'is_paginated': page_obj.has_other_pages() if page_obj else False,
    }

    return render(request, "novels/pages/like_novels.html", context)

