from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile


@receiver(post_save, sender=User)
def create_or_update_profile(sender, instance, created, **kwargs):
    """Whenever a User is created, automatically give them a Profile too."""
    if created:
        Profile.objects.create(user=instance)
    else:
        # If the user already has a profile, just save it (no-op safety net)
        Profile.objects.get_or_create(user=instance)
