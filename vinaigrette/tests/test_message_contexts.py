import os
import tempfile
from types import SimpleNamespace
from unittest.mock import Mock, patch

import polib
import vinaigrette
from django.core import management
from django.test import SimpleTestCase, override_settings


class MessageContextTests(SimpleTestCase):
    def test_identical_messages_preserve_distinct_contexts(self):
        fields = ('menu', 'action', 'plain', 'duplicate')
        model = Mock()
        model._meta = SimpleNamespace(object_name='Label', app_label='example')
        instance = Mock(pk=7)
        instance.untranslated.side_effect = lambda field: 'Open'
        model._default_manager.all.return_value.order_by.return_value.only.return_value = [instance]
        registry = {
            model: {
                'fields': fields,
                'contexts': {'menu': 'menu', 'action': 'action',
                             'duplicate': 'menu'},
                'properties': None, 'manager': None, 'restrict_to': None,
            },
        }
        old_cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as directory:
            locale = os.path.join(directory, 'locale')
            os.makedirs(locale)
            try:
                os.chdir(directory)
                with override_settings(LOCALE_PATHS=(locale,)):
                    with patch.dict(vinaigrette._REGISTRY, registry, clear=True):
                        management.call_command('makemessages', locale=['fr'],
                                                verbosity=0, skip_checks=True)
                catalog = polib.pofile(os.path.join(
                    locale, 'fr', 'LC_MESSAGES', 'django.po'))
                entries = {(entry.msgctxt, entry.msgid): entry.occurrences
                           for entry in catalog}
                self.assertEqual(entries, {
                    ('menu', 'Open'): [('example.Label/menu', '7')],
                    ('action', 'Open'): [('example.Label/action', '7')],
                    (None, 'Open'): [('example.Label/plain', '7')],
                })
                self.assertFalse(os.path.exists('vinaigrette-deleteme.py'))
            finally:
                os.chdir(old_cwd)
