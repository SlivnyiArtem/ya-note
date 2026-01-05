from http import HTTPStatus

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from parameterized import parameterized

from notes.models import Note

User = get_user_model()

LOGIN_URL = settings.LOGIN_URL


class TestRoutes(TestCase):
    def setUp(self):
        pass

    def tearDown(self):
        pass

    @classmethod
    def setUpTestData(cls):
        cls.author_user = User.objects.create_user(username='test_author_user')
        cls.reader_user = User.objects.create_user(username='test_reader_user')
        cls.author_client = Client()
        cls.reader_client = Client()

        cls.author_client.force_login(cls.author_user)
        cls.reader_client.force_login(cls.reader_user)
        cls.note = Note.objects.create(slug='slug_ex', author=cls.author_user)

    @parameterized.expand([
        ('homepage_available', 'notes:home', False),
        ('notes_available', 'notes:list', True),
        ('notes_unavailable_for_anon', 'notes:list',
         False, HTTPStatus.FOUND),
        ('done_available', 'notes:success', True),
        ('done_unavailable_for_anon', 'notes:success',
         False, HTTPStatus.FOUND),
        ('add_available', 'notes:add', True),
        ('add_unavailable_for_anon', 'notes:add',
         False, HTTPStatus.FOUND),

    ])
    def test_paige_available(self, test_name, url_name,
                             is_authorized, expected_status=HTTPStatus.OK):

        client = self.client if not is_authorized else self.author_client
        with self.subTest(case=test_name, name=url_name):
            url = reverse(url_name)
            response = client.get(url)
            self.assertEqual(response.status_code, expected_status)

    @parameterized.expand([
        ('edit_available', 'notes:edit', True),
        ('edit_unavailable_for_not_author',
         'notes:edit', False, HTTPStatus.NOT_FOUND),
        ('note_available', 'notes:detail', True),
        ('note_unavailable_for_not_author',
         'notes:detail', False, HTTPStatus.NOT_FOUND),
        ('delete_available', 'notes:delete', True),
        ('delete_unavailable_for_not_author',
         'notes:delete', False, HTTPStatus.NOT_FOUND),
    ])
    def test_detail_note_interactions_available(self, test_name,
                                                url_name, is_author,
                                                expected_status=HTTPStatus.OK):
        if is_author:
            client = self.author_client
            user = self.author_user
        else:
            client = self.reader_client
            user = self.reader_user
        client.force_login(user)
        with self.subTest(case=test_name, name=url_name):
            url = reverse(url_name, args=(self.note.slug,))
            response = client.get(url)
            self.assertEqual(response.status_code, expected_status)

    @parameterized.expand([
        ("add_redirect", "notes:add"),
        ("edit_redirect", "notes:edit"),
        ("delete_redirect", "notes:delete"),
        ("list_redirect", "notes:list"),
        ("success_redirect", "notes:success"),
        ("detail_redirect", "notes:detail"),
    ])
    def test_redirect_anon_for_login_page(self, test_name,
                                          url_name):
        need_kwargs = (url_name in
                       ['notes:edit', 'notes:delete', 'notes:detail'])
        kwargs = {'slug': self.note.slug} if need_kwargs else None
        url = reverse(url_name, kwargs=kwargs)
        expected_url = f'{LOGIN_URL}?next={url}'
        response = self.client.get(url)
        with self.subTest(case=test_name):
            self.assertRedirects(response, expected_url,
                                 status_code=HTTPStatus.FOUND,
                                 target_status_code=HTTPStatus.OK)

    @parameterized.expand([
        ('registration_full_access', 'users:signup'),
        ('login_full_access', 'users:login'),
    ])
    def test_full_access_pages(self, test_name, url_name):
        url = reverse(url_name)
        response = self.client.get(url)
        with self.subTest(case=test_name):
            self.assertEqual(response.status_code, HTTPStatus.OK)