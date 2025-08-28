-- SQL Queries to find users with rich data for demo

-- 1. Users with most novels
SELECT 
    u.username,
    u.email,
    u.first_name,
    u.last_name,
    COUNT(n.id) as novel_count
FROM accounts_user u
LEFT JOIN novels_novel n ON u.id = n.user_id
GROUP BY u.id, u.username, u.email, u.first_name, u.last_name
HAVING COUNT(n.id) > 0
ORDER BY novel_count DESC
LIMIT 10;

-- 2. Users with most reviews
SELECT 
    u.username,
    u.email,
    u.first_name,
    u.last_name,
    COUNT(r.id) as review_count
FROM accounts_user u
LEFT JOIN interactions_review r ON u.id = r.user_id
GROUP BY u.id, u.username, u.email, u.first_name, u.last_name
HAVING COUNT(r.id) > 0
ORDER BY review_count DESC
LIMIT 10;

-- 3. Users with most comments
SELECT 
    u.username,
    u.email,
    u.first_name,
    u.last_name,
    COUNT(c.id) as comment_count
FROM accounts_user u
LEFT JOIN interactions_comment c ON u.id = c.user_id
GROUP BY u.id, u.username, u.email, u.first_name, u.last_name
HAVING COUNT(c.id) > 0
ORDER BY comment_count DESC
LIMIT 10;

-- 4. Most active users (combined activity)
SELECT 
    u.id,
    u.username,
    u.email,
    u.first_name,
    u.last_name,
    u.date_joined,
    u.last_login,
    u.is_active,
    COALESCE(novel_stats.novel_count, 0) as novel_count,
    COALESCE(review_stats.review_count, 0) as review_count,
    COALESCE(comment_stats.comment_count, 0) as comment_count,
    COALESCE(notification_stats.notification_count, 0) as notification_count,
    (COALESCE(novel_stats.novel_count, 0) * 10 + 
     COALESCE(review_stats.review_count, 0) * 3 + 
     COALESCE(comment_stats.comment_count, 0) * 2 + 
     COALESCE(notification_stats.notification_count, 0)) as activity_score
FROM accounts_user u
LEFT JOIN (
    SELECT user_id, COUNT(*) as novel_count
    FROM novels_novel
    GROUP BY user_id
) novel_stats ON u.id = novel_stats.user_id
LEFT JOIN (
    SELECT user_id, COUNT(*) as review_count
    FROM interactions_review
    GROUP BY user_id
) review_stats ON u.id = review_stats.user_id
LEFT JOIN (
    SELECT user_id, COUNT(*) as comment_count
    FROM interactions_comment
    GROUP BY user_id
) comment_stats ON u.id = comment_stats.user_id
LEFT JOIN (
    SELECT user_id, COUNT(*) as notification_count
    FROM interactions_notification
    GROUP BY user_id
) notification_stats ON u.id = notification_stats.user_id
WHERE (COALESCE(novel_stats.novel_count, 0) > 0 OR 
       COALESCE(review_stats.review_count, 0) > 0 OR 
       COALESCE(comment_stats.comment_count, 0) > 0)
ORDER BY activity_score DESC
LIMIT 10;

-- 5. Get detailed info for a specific user (replace USER_ID with actual ID)
SELECT 
    u.id,
    u.username,
    u.email,
    u.first_name,
    u.last_name,
    u.date_joined,
    u.last_login,
    u.is_staff,
    u.is_active
FROM accounts_user u
WHERE u.id = USER_ID;

-- 6. Get novels for a specific user
SELECT 
    n.id,
    n.title,
    n.description,
    n.created_at,
    n.status
FROM novels_novel n
WHERE n.user_id = USER_ID
ORDER BY n.created_at DESC;

-- 7. Get reviews for a specific user
SELECT 
    r.id,
    r.rating,
    r.content,
    r.created_at,
    n.title as novel_title
FROM interactions_review r
JOIN novels_novel n ON r.novel_id = n.id
WHERE r.user_id = USER_ID
ORDER BY r.created_at DESC;

-- 8. Get comments for a specific user
SELECT 
    c.id,
    c.content,
    c.created_at,
    n.title as novel_title
FROM interactions_comment c
JOIN novels_novel n ON c.novel_id = n.id
WHERE c.user_id = USER_ID
ORDER BY c.created_at DESC;

-- 9. Simple query to get top 5 most active users for demo
SELECT 
    u.id,
    u.username,
    u.email,
    u.first_name || ' ' || u.last_name as full_name,
    (SELECT COUNT(*) FROM novels_novel WHERE user_id = u.id) as novels,
    (SELECT COUNT(*) FROM interactions_review WHERE user_id = u.id) as reviews,
    (SELECT COUNT(*) FROM interactions_comment WHERE user_id = u.id) as comments
FROM accounts_user u
WHERE u.is_active = true
AND ((SELECT COUNT(*) FROM novels_novel WHERE user_id = u.id) > 0
     OR (SELECT COUNT(*) FROM interactions_review WHERE user_id = u.id) > 0
     OR (SELECT COUNT(*) FROM interactions_comment WHERE user_id = u.id) > 0)
ORDER BY 
    (SELECT COUNT(*) FROM novels_novel WHERE user_id = u.id) DESC,
    (SELECT COUNT(*) FROM interactions_review WHERE user_id = u.id) DESC,
    (SELECT COUNT(*) FROM interactions_comment WHERE user_id = u.id) DESC
LIMIT 5;
