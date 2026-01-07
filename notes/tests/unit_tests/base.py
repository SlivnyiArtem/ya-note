from unittest import TestCase

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from notes.models import Note

User = get_user_model()



class BaseTextFixture(TestCase):
    LOGIN_URL = reverse('users:login')
    REDIRECT_URL = f'{reverse('users:login')}?next='
    NOTE_SLUG = 'author_note_slug_ex'
    OTHER_NOTE_SLUG = 'other_note_slug'
    AUTHOR_USERNAME = 'test_author_user'
    READER_USERNAME = 'test_reader_user'

    @classmethod
    def setUpTestData(cls):
        cls.author_user = User.objects.create_user(username=cls.AUTHOR_USERNAME)
        cls.reader_user = User.objects.create_user(username=cls.READER_USERNAME)
        cls.author_client = Client()
        cls.reader_client = Client()

        cls.author_client.force_login(cls.author_user)
        cls.reader_client.force_login(cls.reader_user)
        cls.note = Note.objects.create(slug=cls.NOTE_SLUG,
                                       author=cls.author_user)
        cls.other_note = Note.objects.create(slug=cls.OTHER_NOTE_SLUG,
                                             author=cls.reader_user)