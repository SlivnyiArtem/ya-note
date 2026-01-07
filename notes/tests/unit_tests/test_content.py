import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from notes.forms import NoteForm
from notes.models import Note
from notes.tests.unit_tests.base import BaseTextFixture

User = get_user_model()

class TestContent(BaseTextFixture):
    BaseTextFixture.setUpTestData()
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

    def test_forms_send_to_endpoints(self):
        for view_name, view_kwargs in zip(['notes:edit', 'notes:add'], [{"slug": "slug_ex"}, None]):
            with self.subTest(name=view_name, view_kwargs=view_kwargs):
                url = reverse(view_name, kwargs=view_kwargs)
                response = self.author_client.get(url)
                self.assertIn('form', response.context)
                self.assertIsInstance(response.context['form'], NoteForm)
