from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class ProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice', password='pass12345')

    def test_profile_page_loads_for_existing_user(self):
        response = self.client.get(reverse('profile', kwargs={'username': 'alice'}))
        self.assertEqual(response.status_code, 200)

    def test_profile_page_404s_for_unknown_user(self):
        response = self.client.get(reverse('profile', kwargs={'username': 'does-not-exist'}))
        self.assertEqual(response.status_code, 404)

    def test_edit_profile_requires_login(self):
        response = self.client.get(reverse('edit_profile'))
        self.assertEqual(response.status_code, 302)  # redirected to login

    def test_logged_in_user_can_edit_own_profile(self):
        self.client.login(username='alice', password='pass12345')
        response = self.client.post(reverse('edit_profile'), {'bio': 'Plant enthusiast'})
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.bio, 'Plant enthusiast')

    def test_karma_starts_at_zero(self):
        self.assertEqual(self.user.profile.karma, 0)
