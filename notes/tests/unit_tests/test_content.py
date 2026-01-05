from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from parameterized import parameterized

from notes.forms import NoteForm
from notes.models import Note

User = get_user_model()


class TestContent(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author_user = User.objects.create_user(username='test_author_user')
        cls.reader_user = User.objects.create_user(username='test_reader_user')
        cls.author_client = Client()

        cls.author_client.force_login(cls.author_user)
        cls.note = Note.objects.create(slug='slug_ex', author=cls.author_user)
        cls.other_note = Note.objects.create(slug='', author=cls.reader_user)

    def test_notes_content(self):
        client = self.author_client
        url = reverse('notes:list')
        response = client.get(url)
        expected_queryset = Note.objects.filter(author=self.note.pk)
        self.assertIn(self.note, response.context['object_list'])
        self.assertQuerySetEqual(expected_queryset,
                                 response.context['object_list'])

    def test_user_see_only_his_notes(self):
        url = reverse('notes:list')
        response = self.author_client.get(url)
        object_list = response.context['object_list']
        author_note_ids = list(object_list.values_list('id', flat=True))
        self.assertIn(self.note.id, author_note_ids)
        self.assertNotIn(self.other_note.id, author_note_ids)

    @parameterized.expand([
        ('notes:edit', {"slug": "slug_ex"}),
        ('notes:add', None),
    ])
    def test_forms_send_to_endpoints(self, view_name, view_kwargs):
        url = reverse(view_name, kwargs=view_kwargs)
        response = self.author_client.get(url)
        self.assertIn('form', response.context)
        self.assertIsInstance(response.context['form'], NoteForm)
