#!/usr/bin/env python3
"""
Script to find users with rich data for demo purposes
Run this with: python manage.py shell < find_demo_users.py
"""

from django.db.models import Count, Q
from accounts.models import User
from novels.models import Novel
from interactions.models import Review, Comment, Notification

print("=" * 60)
print("FINDING USERS WITH RICH DATA FOR DEMO")
print("=" * 60)

# Query 1: Users with most novels
print("\n1. TOP 10 USERS WITH MOST NOVELS:")
print("-" * 40)
users_with_novels = User.objects.annotate(
    novel_count=Count('novels')
).filter(novel_count__gt=0).order_by('-novel_count')[:10]

for user in users_with_novels:
    print(f"Username: {user.username}")
    print(f"Email: {user.email}")
    print(f"Novels: {user.novel_count}")
    print(f"Full name: {user.get_full_name()}")
    print("-" * 20)

# Query 2: Users with most reviews
print("\n2. TOP 10 USERS WITH MOST REVIEWS:")
print("-" * 40)
users_with_reviews = User.objects.annotate(
    review_count=Count('reviews')
).filter(review_count__gt=0).order_by('-review_count')[:10]

for user in users_with_reviews:
    print(f"Username: {user.username}")
    print(f"Email: {user.email}")
    print(f"Reviews: {user.review_count}")
    print(f"Full name: {user.get_full_name()}")
    print("-" * 20)

# Query 3: Users with most comments
print("\n3. TOP 10 USERS WITH MOST COMMENTS:")
print("-" * 40)
users_with_comments = User.objects.annotate(
    comment_count=Count('comments')
).filter(comment_count__gt=0).order_by('-comment_count')[:10]

for user in users_with_comments:
    print(f"Username: {user.username}")
    print(f"Email: {user.email}")
    print(f"Comments: {user.comment_count}")
    print(f"Full name: {user.get_full_name()}")
    print("-" * 20)

# Query 4: Users with most overall activity (combined score)
print("\n4. TOP 10 MOST ACTIVE USERS (COMBINED ACTIVITY):")
print("-" * 40)
most_active_users = User.objects.annotate(
    novel_count=Count('novels'),
    review_count=Count('reviews'),
    comment_count=Count('comments'),
    notification_count=Count('notifications')
).filter(
    Q(novel_count__gt=0) | Q(review_count__gt=0) | Q(comment_count__gt=0)
).extra(
    select={
        'activity_score': 'novels_novel.id + interactions_review.id + interactions_comment.id'
    }
).order_by('-novel_count', '-review_count', '-comment_count')[:10]

for user in most_active_users:
    print(f"Username: {user.username}")
    print(f"Email: {user.email}")
    print(f"Novels: {user.novel_count}")
    print(f"Reviews: {user.review_count}")
    print(f"Comments: {user.comment_count}")
    print(f"Notifications: {user.notification_count}")
    print(f"Full name: {user.get_full_name()}")
    print(f"Is Active: {user.is_active}")
    print("-" * 20)

# Query 5: Detailed info for top 5 most active users
print("\n5. DETAILED INFO FOR TOP 5 CANDIDATES:")
print("-" * 40)
top_candidates = User.objects.annotate(
    novel_count=Count('novels'),
    review_count=Count('reviews'),
    comment_count=Count('comments')
).filter(
    Q(novel_count__gt=0) | Q(review_count__gt=0) | Q(comment_count__gt=0)
).order_by('-novel_count', '-review_count', '-comment_count')[:5]

for i, user in enumerate(top_candidates, 1):
    print(f"\n--- CANDIDATE #{i} ---")
    print(f"Username: {user.username}")
    print(f"Email: {user.email}")
    print(f"Full name: {user.get_full_name()}")
    print(f"Date joined: {user.date_joined}")
    print(f"Last login: {user.last_login}")
    print(f"Is staff: {user.is_staff}")
    print(f"Is active: {user.is_active}")
    
    # Get their novels
    novels = Novel.objects.filter(user=user)[:3]
    print(f"\nNovels ({user.novel_count} total):")
    for novel in novels:
        print(f"  - {novel.title}")
    
    # Get their recent reviews
    reviews = Review.objects.filter(user=user).order_by('-created_at')[:3]
    print(f"\nRecent Reviews ({user.review_count} total):")
    for review in reviews:
        print(f"  - {review.novel.title}: {review.rating}/5 stars")
    
    # Get their recent comments
    comments = Comment.objects.filter(user=user).order_by('-created_at')[:3]
    print(f"\nRecent Comments ({user.comment_count} total):")
    for comment in comments:
        print(f"  - On {comment.novel.title}: {comment.content[:50]}...")
    
    print("=" * 40)

print("\n" + "=" * 60)
print("DEMO USER SELECTION COMPLETE")
print("Choose 2 users from the candidates above for your demo!")
print("=" * 60)
