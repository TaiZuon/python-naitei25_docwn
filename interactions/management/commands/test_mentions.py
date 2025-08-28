from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from interactions.models import Comment, Notification
from interactions.utils import MentionProcessor
from novels.models import Novel
from constants import NotificationTypeChoices

User = get_user_model()

class Command(BaseCommand):
    help = 'Test mention notifications functionality'

    def handle(self, *args, **options):
        # Tạo test users nếu chưa có
        sender = User.objects.get_or_create(
            username='test_sender',
            defaults={'email': 'sender@test.com'}
        )[0]
        
        mentioned_user = User.objects.get_or_create(
            username='test_mentioned',
            defaults={'email': 'mentioned@test.com'}
        )[0]
        
        # Tạo novel nếu chưa có
        novel = Novel.objects.first()
        if not novel:
            self.stdout.write(self.style.ERROR('Không tìm thấy novel nào. Vui lòng tạo novel trước.'))
            return
            
        # Test content với mention
        test_content = f"Hello @{mentioned_user.username}, how are you?"
        
        # Tạo comment
        comment = Comment.objects.create(
            novel=novel,
            user=sender,
            content=test_content
        )
        
        # Test extract mentions
        mentions = MentionProcessor.extract_mentions(test_content)
        self.stdout.write(f"Extracted mentions: {mentions}")
        
        # Test process mentions
        processed_content = MentionProcessor.process_mentions(test_content, comment, sender)
        self.stdout.write(f"Processed content: {processed_content}")
        
        # Kiểm tra notification được tạo
        mention_notifications = Notification.objects.filter(
            user=mentioned_user,
            type=NotificationTypeChoices.MENTION
        )
        
        self.stdout.write(f"Created {mention_notifications.count()} mention notifications")
        
        for notification in mention_notifications:
            self.stdout.write(f"- {notification.title}: {notification.content}")
            
        self.stdout.write(self.style.SUCCESS('Test completed successfully!'))
