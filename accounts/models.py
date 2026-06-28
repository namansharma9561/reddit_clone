from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse


class Profile(models.Model):
    """Extra info attached to every Django User via a one-to-one link."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(max_length=300, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}'s profile"

    def get_absolute_url(self):
        return reverse('profile', kwargs={'username': self.user.username})

    @property
    def karma(self):
        """Sum of votes received across all of this user's posts and comments."""
        from forum.models import Vote
        post_karma = Vote.objects.filter(post__author=self.user).aggregate(
            total=models.Sum('value'))['total'] or 0
        comment_karma = Vote.objects.filter(comment__author=self.user).aggregate(
            total=models.Sum('value'))['total'] or 0
        return post_karma + comment_karma
