from django.db.models import Avg, Count
from django.db import transaction
from novels.models import Novel
from interactions.models import Review


class RatingCalculationService:
    """Service to handle novel rating calculations based on reviews"""
    
    @staticmethod
    def calculate_novel_rating(novel):
        """Calculate and update the average rating for a novel based on its active reviews"""
        with transaction.atomic():
            # Get all active reviews for this novel
            reviews = Review.objects.filter(novel=novel, is_active=True)
            
            if reviews.exists():
                # Calculate average rating
                avg_data = reviews.aggregate(
                    avg_rating=Avg('rating'),
                    review_count=Count('id')
                )
                
                # Round to 1 decimal place
                new_rating = round(avg_data['avg_rating'], 1)
                novel.rating_avg = new_rating
                novel.save(update_fields=['rating_avg'])
                
                return new_rating, avg_data['review_count']
            else:
                # No reviews, set rating to 0
                novel.rating_avg = 0.0
                novel.save(update_fields=['rating_avg'])
                
                return 0.0, 0
    
    @staticmethod
    def calculate_novel_rating_by_slug(novel_slug):
        """Calculate rating for a novel by its slug"""
        try:
            novel = Novel.objects.get(slug=novel_slug, deleted_at__isnull=True)
            return RatingCalculationService.calculate_novel_rating(novel)
        except Novel.DoesNotExist:
            return None, None
    
    @staticmethod
    def calculate_all_novel_ratings():
        """Recalculate ratings for all novels - useful for maintenance"""
        novels = Novel.objects.filter(deleted_at__isnull=True)
        updated_count = 0
        
        for novel in novels:
            rating, count = RatingCalculationService.calculate_novel_rating(novel)
            updated_count += 1
            
        return updated_count
