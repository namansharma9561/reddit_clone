from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Community(models.Model):
    """A topic-based space users can join and post in, e.g. r/django-help."""

    name = models.SlugField(max_length=50, unique=True, help_text="Used in the URL, e.g. 'django-help'")
    display_name = models.CharField(max_length=100)
    description = models.TextField(max_length=500, blank=True)
    creator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_communities')
    members = models.ManyToManyField(User, related_name='joined_communities', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['display_name']
        verbose_name_plural = 'communities'

    def __str__(self):
        return f"c/{self.name}"

    def save(self, *args, **kwargs):
        if not self.name:
            self.name = slugify(self.display_name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('community_detail', kwargs={'slug': self.name})

    @property
    def member_count(self):
        return self.members.count()


class Post(models.Model):
    """A submission inside a Community: either a text post, a link post, or an image post."""

    title = models.CharField(max_length=300)
    body = models.TextField(blank=True, help_text="Optional text content")
    link = models.URLField(blank=True, help_text="Optional external link")
    image = models.ImageField(upload_to='posts/%Y/%m/', blank=True, null=True)

    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='posts')
    community = models.ForeignKey(Community, on_delete=models.CASCADE, related_name='posts')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('post_detail', kwargs={'pk': self.pk})

    @property
    def score(self):
        result = self.votes.aggregate(total=models.Sum('value'))['total']
        return result or 0

    @property
    def comment_count(self):
        return self.comments.count()


class Comment(models.Model):
    """A comment on a Post. Can reply to the post directly, or to another comment (self-FK = nesting)."""

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='comments')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')

    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Comment by {self.author} on {self.post}"

    @property
    def score(self):
        result = self.votes.aggregate(total=models.Sum('value'))['total']
        return result or 0

    @property
    def is_reply(self):
        return self.parent_id is not None


class Vote(models.Model):
    """One user's upvote (+1) or downvote (-1) on either a Post or a Comment (never both)."""

    UPVOTE = 1
    DOWNVOTE = -1
    VALUE_CHOICES = [(UPVOTE, 'Upvote'), (DOWNVOTE, 'Downvote')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='votes')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, null=True, blank=True, related_name='votes')
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, null=True, blank=True, related_name='votes')
    value = models.SmallIntegerField(choices=VALUE_CHOICES)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'post'], name='unique_user_post_vote'),
            models.UniqueConstraint(fields=['user', 'comment'], name='unique_user_comment_vote'),
            models.CheckConstraint(
                condition=(
                    models.Q(post__isnull=False, comment__isnull=True)
                    | models.Q(post__isnull=True, comment__isnull=False)
                ),
                name='vote_targets_exactly_one',
            ),
        ]

    def __str__(self):
        target = self.post or self.comment
        return f"{self.user} voted {self.value} on {target}"
