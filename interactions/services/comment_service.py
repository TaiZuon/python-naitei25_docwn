from django.core.paginator import Paginator
from django.db.models import Prefetch
from interactions.models import Comment
from constants import  PAGINATOR_COMMENT_LIST, DEFAULT_PAGE_NUMBER

class CommentService:
    @staticmethod
    def get_novel_comments(novel, page=DEFAULT_PAGE_NUMBER):
        """Lấy comment cha theo phân trang với tất cả replies đa cấp"""
        # Tạo prefetch cho replies đa cấp
        replies_prefetch = Prefetch(
            'replies',
            queryset=Comment.objects.filter(is_active=True)
                .select_related('user', 'user__profile')
                .prefetch_related(
                    Prefetch(
                        'replies',
                        queryset=Comment.objects.filter(is_active=True)
                            .select_related('user', 'user__profile')
                            .prefetch_related(
                                Prefetch(
                                    'replies',
                                    queryset=Comment.objects.filter(is_active=True)
                                        .select_related('user', 'user__profile')
                                        .order_by('created_at')
                                )
                            )
                            .order_by('created_at')
                    )
                )
                .order_by('created_at')
        )
        
        comments_qs = Comment.objects.filter(
            novel=novel,
            parent_comment__isnull=True,
            is_active=True
        ).select_related("user", "user__profile").prefetch_related(replies_prefetch).order_by("-created_at")

        paginator = Paginator(comments_qs, PAGINATOR_COMMENT_LIST)
        page_obj = paginator.get_page(page)
        return page_obj
