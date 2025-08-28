#!/usr/bin/env python3
"""
Simple script to find users with rich data for demo purposes
"""

from django.db.models import Count
from accounts.models import User
from novels.models import Novel
from interactions.models import Review, Comment

print("=" * 60)
print("FINDING USERS WITH RICH DATA FOR DEMO")
print("=" * 60)

# Get all users with any activity
active_users = []

for user in User.objects.filter(is_active=True):
    novel_count = Novel.objects.filter(created_by=user).count()
    review_count = Review.objects.filter(user=user).count()
    comment_count = Comment.objects.filter(user=user).count()
    
    if novel_count > 0 or review_count > 0 or comment_count > 0:
        activity_score = novel_count * 10 + review_count * 3 + comment_count * 2
        active_users.append({
            'user': user,
            'novels': novel_count,
            'reviews': review_count,
            'comments': comment_count,
            'activity_score': activity_score
        })

# Sort by activity score
active_users.sort(key=lambda x: x['activity_score'], reverse=True)

print(f"\nFound {len(active_users)} active users")
print("\nTOP 10 MOST ACTIVE USERS:")
print("-" * 40)

for i, data in enumerate(active_users[:10], 1):
    user = data['user']
    print(f"\n#{i}. {user.username}")
    print(f"   Email: {user.email}")
    print(f"   Display name: {user.get_name()}")
    print(f"   Novels: {data['novels']}")
    print(f"   Reviews: {data['reviews']}")
    print(f"   Comments: {data['comments']}")
    print(f"   Activity Score: {data['activity_score']}")
    print(f"   Date joined: {user.date_joined}")
    print(f"   Last login: {user.last_login}")

print("\n" + "=" * 60)
print("RECOMMENDED FOR DEMO:")
print("=" * 60)

if len(active_users) >= 2:
    print("\nTOP 2 CANDIDATES:")
    for i, data in enumerate(active_users[:2], 1):
        user = data['user']
        print(f"\n--- DEMO USER #{i} ---")
        print(f"Username: {user.username}")
        print(f"Email: {user.email}")
        print(f"Password: Use your admin to reset or check seed data")
        print(f"Activity Summary:")
        print(f"  - {data['novels']} novels")
        print(f"  - {data['reviews']} reviews") 
        print(f"  - {data['comments']} comments")
        
        # Show some sample novels
        novels = Novel.objects.filter(created_by=user)[:3]
        if novels:
            print(f"  Sample novels:")
            for novel in novels:
                print(f"    - {novel.name}")
        
        print(f"  Activity Score: {data['activity_score']}")
        print("-" * 30)

print("\nThese users have the richest data for demonstration purposes!")
