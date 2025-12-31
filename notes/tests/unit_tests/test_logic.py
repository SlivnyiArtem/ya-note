from http import HTTPStatus
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse
from parameterized import parameterized

from notes.models import Note

User = get_user_model()


class NotesAccessRestrictionsTest(TestCase):
    LOGIN_URL = reverse('users:login')
    REDIRECT_URL = f"{reverse("users:login")}?next="
    NOTE_SLUG = "author_note_slug_ex"
    OTHER_NOTE_SLUG = "other_note_slug"

    @classmethod
    def setUpTestData(cls):
        cls.author_user = User.objects.create_user(username='test_author_user')
        cls.reader_user = User.objects.create_user(username='test_reader_user')
        cls.author_client = Client()
        cls.reader_client = Client()

        cls.author_client.force_login(cls.author_user)
        cls.reader_client.force_login(cls.reader_user)
        cls.note = Note.objects.create(slug=cls.NOTE_SLUG,
                                       author=cls.author_user)
        cls.other_note = Note.objects.create(slug=cls.OTHER_NOTE_SLUG,
                                             author=cls.reader_user)

        cls.factory = RequestFactory()

        cls.form_data = {"slug": "form_1_data",
                         "title": 'Заголовок',
                         "text": 'Текст'}
        cls.updated_slug_form_data = {"slug": "another_form_1_data",
                                      "title": 'Заголовок',
                                      "text": 'Новый текст'}

    def test_create_note_restrictions(self):
        for client, is_authorized in zip([self.author_client, self.client],
                                         [True, False]):
            url = reverse("notes:add")
            notes_count_orig = Note.objects.count()
            response = client.post(url, data=self.form_data)
            if is_authorized:
                self.assertEqual(notes_count_orig + 1, Note.objects.count())
            else:
                redirect_url = self.REDIRECT_URL + f"{reverse('notes:add')}"
                self.assertRedirects(response, redirect_url)
                self.assertEqual(notes_count_orig, Note.objects.count())

    @parameterized.expand([
        ({"slug": "author_note_slug_ex"}, True),
        ({"slug": "other_note_slug"}, False),
    ])
    def test_change_note_restrictions(self, kwargs, expected_success):
        url_name = "notes:edit"
        url = reverse(url_name, kwargs=kwargs)
        response = self.author_client.post(url,
                                           data=self.updated_slug_form_data)
        if expected_success:
            self.assertRedirects(response, reverse('notes:success'))
            self.assertEqual(Note.objects.get(
                slug=self.updated_slug_form_data["slug"]).text,
                self.updated_slug_form_data["text"])
        else:
            self.assertEqual(response.status_code, HTTPStatus.NOT_FOUND)
            self.assertEqual(Note.objects.get(slug=kwargs["slug"]).text, "")

    @parameterized.expand([
        ({"slug": "author_note_slug_ex"}, True),
        ({"slug": "other_note_slug"}, False),
    ])
    def test_delete_note_restrictions(self, kwargs, expected_success):
        url_name = "notes:delete"
        url = reverse(url_name, kwargs=kwargs)
        response = self.author_client.post(url,
                                           data=self.updated_slug_form_data)
        if expected_success:
            self.assertRedirects(response, reverse('notes:success'))
            self.assertEqual(Note.objects.count(), 1)
        else:
            self.assertEqual(response.status_code, HTTPStatus.NOT_FOUND)
            self.assertEqual(Note.objects.count(), 2)


class NoteInnerLogicTest(TestCase):
    SLUG_EXISTS_MSG = ("такой slug уже существует, "
                       "придумайте уникальное значение!")

    @classmethod
    def setUpTestData(cls):
        cls.author_user = User.objects.create_user(username='test_author_user')
        cls.author_client = Client()

        cls.author_client.force_login(cls.author_user)
        cls.form_data = {"slug": "form_1_data",
                         "title": 'Заголовок', "text": 'Текст'}
        cls.form_data_dupl = {"slug": "form_1_data",
                              "title": 'Заголовок другой',
                              "text": 'Текст другой'}
        cls.empty_slug_form_data = {"slug": "",
                                    "title": 'Заголовок',
                                    "text": 'Новый текст'}

    def test_unique_slug(self):
        url = reverse("notes:add")
        response = self.author_client.post(url, data=self.form_data)
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        response = self.author_client.post(url, data=self.form_data_dupl)
        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertFormError(
            response.context['form'],
            'slug',
            [f'form_1_data - {self.SLUG_EXISTS_MSG}']
        )
        self.assertEqual(Note.objects.count(), 1)

    @mock.patch('notes.forms.slugify')
    def test_auto_formable_slug(self, mock_function):
        Note.objects.filter(title="Заголовок").delete()
        mocked_value = "zagolovok_mock"
        mock_function.return_value = mocked_value
        url = reverse("notes:add")
        response = self.author_client.post(url, data=self.empty_slug_form_data)
        self.assertRedirects(response, reverse('notes:success'))
        mock_function.assert_called_once()
        self.assertTrue(Note.objects.filter(
            title='Заголовок').exists())
        self.assertEqual(mocked_value, Note.objects.get(
            title='Заголовок').slug)
