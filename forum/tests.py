from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Comment, Community, Post, Vote


class CommunityModelTests(TestCase):
    def test_slug_auto_generated_from_display_name(self):
        community = Community.objects.create(display_name="House Plants")
        self.assertEqual(community.name, "house-plants")

    def test_member_count_reflects_membership(self):
        community = Community.objects.create(display_name="Books")
        user = User.objects.create_user("reader", password="pass12345")
        self.assertEqual(community.member_count, 0)
        community.members.add(user)
        self.assertEqual(community.member_count, 1)


class PostAndCommentModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", password="pass12345")
        self.community = Community.objects.create(display_name="Plants", creator=self.user)
        self.post = Post.objects.create(title="Hello", body="World", author=self.user, community=self.community)

    def test_post_score_with_no_votes_is_zero(self):
        self.assertEqual(self.post.score, 0)

    def test_post_score_reflects_votes(self):
        bob = User.objects.create_user("bob", password="pass12345")
        Vote.objects.create(user=self.user, post=self.post, value=Vote.UPVOTE)
        Vote.objects.create(user=bob, post=self.post, value=Vote.DOWNVOTE)
        # net score should be 0 (one up, one down)
        self.assertEqual(self.post.score, 0)

    def test_comment_can_reply_to_another_comment(self):
        top = Comment.objects.create(post=self.post, author=self.user, body="Top level")
        reply = Comment.objects.create(post=self.post, author=self.user, body="A reply", parent=top)
        self.assertTrue(reply.is_reply)
        self.assertIn(reply, top.replies.all())

    def test_vote_cannot_target_post_and_comment_simultaneously(self):
        comment = Comment.objects.create(post=self.post, author=self.user, body="x")
        with self.assertRaises(Exception):
            Vote.objects.create(user=self.user, post=self.post, comment=comment, value=1)


class AuthenticationTests(TestCase):
    def test_signup_creates_user_and_logs_in(self):
        response = self.client.post(reverse('signup'), {
            'username': 'newuser',
            'email': 'new@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        }, follow=True)
        self.assertTrue(User.objects.filter(username='newuser').exists())
        self.assertTrue(response.context['user'].is_authenticated)

    def test_signup_creates_matching_profile_via_signal(self):
        User.objects.create_user('signaltest', password='pass12345')
        user = User.objects.get(username='signaltest')
        self.assertTrue(hasattr(user, 'profile'))


class CrudAndAuthorizationTests(TestCase):
    """Covers CRUD on posts plus the authorization rule: only the author may edit/delete."""

    def setUp(self):
        self.alice = User.objects.create_user("alice", password="pass12345")
        self.bob = User.objects.create_user("bob", password="pass12345")
        self.community = Community.objects.create(display_name="Plants", creator=self.alice)
        self.community.members.add(self.alice)
        self.post = Post.objects.create(
            title="Original title", body="Original body", author=self.alice, community=self.community
        )

    def test_anonymous_user_cannot_create_post(self):
        response = self.client.post(
            reverse('create_post', kwargs={'slug': self.community.name}),
            {'title': 'Should fail', 'body': 'x'},
        )
        self.assertEqual(response.status_code, 302)  # redirected to login
        self.assertFalse(Post.objects.filter(title='Should fail').exists())

    def test_author_can_edit_own_post(self):
        self.client.login(username='alice', password='pass12345')
        response = self.client.post(
            reverse('post_edit', kwargs={'pk': self.post.pk}),
            {'title': 'Updated title', 'body': 'Updated body'},
        )
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, 'Updated title')

    def test_non_author_cannot_edit_post(self):
        self.client.login(username='bob', password='pass12345')
        response = self.client.get(reverse('post_edit', kwargs={'pk': self.post.pk}))
        self.assertEqual(response.status_code, 403)

    def test_non_author_cannot_delete_post(self):
        self.client.login(username='bob', password='pass12345')
        response = self.client.post(reverse('post_delete', kwargs={'pk': self.post.pk}))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Post.objects.filter(pk=self.post.pk).exists())

    def test_author_can_delete_own_post(self):
        self.client.login(username='alice', password='pass12345')
        self.client.post(reverse('post_delete', kwargs={'pk': self.post.pk}))
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())

    def test_voting_toggles_off_on_second_identical_click(self):
        self.client.login(username='bob', password='pass12345')
        url = reverse('vote', kwargs={'target_type': 'post', 'pk': self.post.pk, 'direction': 'up'})
        self.client.post(url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(Vote.objects.filter(user=self.bob, post=self.post).count(), 1)
        self.client.post(url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(Vote.objects.filter(user=self.bob, post=self.post).count(), 0)


class ErrorHandlingTests(TestCase):
    def test_nonexistent_post_returns_404(self):
        response = self.client.get(reverse('post_detail', kwargs={'pk': 99999}))
        self.assertEqual(response.status_code, 404)

    def test_nonexistent_community_returns_404(self):
        response = self.client.get(reverse('community_detail', kwargs={'slug': 'does-not-exist'}))
        self.assertEqual(response.status_code, 404)
