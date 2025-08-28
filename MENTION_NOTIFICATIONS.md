# Mention Notification System

## Overview

The mention notification system allows users to receive notifications when they are mentioned in comments using the `@username` syntax.

## Features

### 1. **Automatic Mention Detection**
- Detects `@username` patterns in comments
- Validates that mentioned users exist and are active
- Highlights mentions with clickable links

### 2. **Real-time Notifications**
- Sends instant notifications via Server-Sent Events (SSE)
- Shows popup notifications for immediate visibility
- Updates notification badge counters

### 3. **Notification Types**
The system supports these notification types:
- `MENTION` - When a user is mentioned in a comment
- `COMMENT` - New comments on a novel
- `REPLY` - Replies to comments
- `REVIEW` - New reviews
- `LIKE` - Comment likes
- `REPORT` - Reports
- `SYSTEM` - System notifications

### 4. **Visual Indicators**
Each notification type has a unique icon:
- 📧 `@` for mentions (blue)
- 💬 Message for comments (blue)
- ↩️ Reply for comment replies (green)
- ⭐ Star for reviews (yellow)
- ❤️ Heart for likes (red)
- 🚩 Flag for reports (orange)
- ⚙️ Gear for system notifications (gray)

## Usage

### In Comments
Simply type `@username` in your comment:
```
This is a great chapter @john_doe! What do you think @jane_smith?
```

### In Code
To create mention notifications programmatically:

```python
from interactions.utils import MentionProcessor
from interactions.models import Comment

# After creating a comment
comment = Comment.objects.create(...)
MentionProcessor.process_mentions(comment.content, comment, request.user)
```

### Direct Notification Creation
```python
from interactions.services import NotificationService
from constants import NotificationTypeChoices

NotificationService.create_notification(
    user=target_user,
    title="You were mentioned",
    content="Someone mentioned you in a comment",
    notification_type=NotificationTypeChoices.MENTION,
    redirect_url="/novels/some-novel/#comment-123"
)
```

## Frontend Integration

### Templates
Mentions are automatically highlighted in templates using the `highlight_mentions` filter:
```django
{{ comment.content|highlight_mentions }}
```

### JavaScript
The notification system automatically handles:
- Real-time popup notifications
- Notification list management
- Badge count updates
- Click-to-redirect functionality

## Testing

Run the test command to verify functionality:
```bash
python manage.py test_mentions
```

## Database Schema

The `Notification` model includes:
- `user` - Target user for the notification
- `type` - Notification type (including 'MENTION')
- `title` - Notification title
- `content` - Notification message
- `is_read` - Read status
- `redirect_url` - URL to redirect when clicked
- `created_at` - Timestamp

## Configuration

### CSS Styling
Mention highlights are styled in `/static/interactions/css/mentions.css`:
```css
.mention-highlight {
    background-color: #e3f2fd;
    color: #1976d2;
    padding: 1px 3px;
    border-radius: 3px;
    font-weight: 500;
}
```

### Notification Icons
Icons are configurable in the JavaScript notification manager and Django templates.

## Security Considerations

- Only active users can be mentioned
- Mentions are properly escaped to prevent XSS
- Users cannot mention themselves
- Notifications respect user privacy settings

## Performance

- Efficient database queries with proper indexing
- Real-time delivery via SSE with connection management
- Paginated notification loading
- Automatic cleanup of old connections
