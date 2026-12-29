from django.test import SimpleTestCase

from . import blip_model


class BlipModelTests(SimpleTestCase):
    def test_generate_blip_captions_reports_unavailable_environment(self):
        with self.assertRaises(RuntimeError):
            blip_model.generate_blip_captions("dummy.jpg")
