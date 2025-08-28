# interactions/views/api/user_search.py
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from accounts.models import User


@login_required
def search_users(request):
    """API để tìm kiếm users cho mention trong comment"""
    query = request.GET.get('q', '').strip()
    
    if len(query) < 1:
        return JsonResponse({'success': True, 'users': []})
    
    # Tìm kiếm users theo username only
    users = User.objects.filter(
        Q(username__icontains=query),
        is_active=True
    ).exclude(id=request.user.id)[:10]  # Loại trừ chính user hiện tại và giới hạn 10 kết quả
    
    users_data = []
    for user in users:
        try:
            avatar = user.profile.get_avatar() if hasattr(user, 'profile') and user.profile else '/static/novels/images/avatar.png'
        except:
            avatar = '/static/novels/images/avatar.png'
            
        users_data.append({
            'id': user.id,
            'username': user.username,
            'avatar': avatar,
            'display_name': user.profile.display_name if hasattr(user, 'profile') and user.profile and user.profile.display_name else user.username
        })
    
    return JsonResponse({
        'success': True,
        'users': users_data
    })
