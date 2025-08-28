# interactions/templatetags/mention_tags.py
from django import template
from django.utils.safestring import mark_safe
from interactions.utils import MentionProcessor

register = template.Library()

@register.filter
def highlight_mentions(content):
    """Template filter để highlight mentions trong comment content"""
    if not content:
        return content
    return mark_safe(MentionProcessor.highlight_mentions(content))
