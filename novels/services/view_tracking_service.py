from django.db import transaction
from constants import VIEW_COUNT_SESSION_TIMEOUT


class ViewTrackingService:
    """
    Service to handle view count tracking for novels
    
    View counts are incremented when users actually read novel content (chapters),
    not when they just browse the novel detail page. This provides a more accurate
    measure of reader engagement.
    """
    
    @staticmethod
    def increment_novel_view_count(request, novel):
        """
        Increment view count for a novel, avoiding duplicate counts from same session
        
        Args:
            request: Django request object
            novel: Novel instance to increment view count for
            
        Returns:
            bool: True if view count was incremented, False if already counted in session
        """
        session_key = f'viewed_novel_{novel.id}'
        
        # Check if this novel was already viewed in this session
        if not request.session.get(session_key):
            # Use atomic transaction to ensure data consistency
            with transaction.atomic():
                # Select for update to prevent race conditions
                novel_to_update = novel.__class__.objects.select_for_update().get(id=novel.id)
                novel_to_update.view_count += 1
                novel_to_update.save(update_fields=['view_count'])
                
                # Update the current novel instance with new count
                novel.view_count = novel_to_update.view_count
            
            # Mark this novel as viewed in session
            request.session[session_key] = True
            
            # Set session expiry if session supports it
            if hasattr(request.session, 'set_expiry'):
                request.session.set_expiry(VIEW_COUNT_SESSION_TIMEOUT)
            
            return True
        
        return False
    
    @staticmethod
    def get_novel_session_key(novel_id):
        """Get the session key for novel view tracking"""
        return f'viewed_novel_{novel_id}'
    
    @staticmethod
    def has_viewed_novel_in_session(request, novel):
        """Check if user has already viewed this novel in current session"""
        session_key = ViewTrackingService.get_novel_session_key(novel.id)
        return bool(request.session.get(session_key))
