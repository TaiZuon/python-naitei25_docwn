# interactions/utils/mention_processor.py
import re
from django.contrib.auth import get_user_model
from django.template.loader import render_to_string

User = get_user_model()

class MentionProcessor:
    @staticmethod
    def extract_mentions(content):
        """Trích xuất các @username từ nội dung comment"""
        pattern = r'@(\w+)'
        matches = re.findall(pattern, content)
        return list(set(matches))  # Loại bỏ trùng lặp
    
    @staticmethod
    def get_mentioned_users(usernames):
        """Lấy danh sách User objects từ usernames"""
        return User.objects.filter(
            username__in=usernames,
            is_active=True
        )
    
    @staticmethod
    def highlight_mentions(content):
        """Highlight các @username trong content"""
        def replace_mention(match):
            username = match.group(1)
            try:
                user = User.objects.get(username=username, is_active=True)
                return f'<a href="/accounts/profile/{username}/" class="mention-highlight">@{username}</a>'
            except User.DoesNotExist:
                return f'@{username}'
        
        pattern = r'@(\w+)'
        return re.sub(pattern, replace_mention, content)
    
    @staticmethod
    def process_mentions(content, comment, sender):
        """Xử lý mentions: tạo thông báo và highlight"""
        usernames = MentionProcessor.extract_mentions(content)
        
        if usernames:
            mentioned_users = MentionProcessor.get_mentioned_users(usernames)
            
            # Tạo thông báo cho những users được mention
            for user in mentioned_users:
                if user != sender:  # Không gửi thông báo cho chính mình
                    # TODO: Tạo notification cho user được mention
                    # Có thể implement sau khi có notification system
                    pass
        
        # Trả về content đã được highlight
        return MentionProcessor.highlight_mentions(content)
