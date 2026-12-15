import types
import unittest

from src.camera_settings import exposure_controls


class CameraSettingsTests(unittest.TestCase):
    def setUp(self):
        self.camera = types.SimpleNamespace(camera_controls={'ExposureValue':(-8.0,8.0,0.0)})

    def test_negative_positive_and_zero_compensation(self):
        for ev in (-8,-1,0,0.5,8):
            with self.subTest(ev=ev):
                self.assertEqual(exposure_controls(self.camera,ev),{'ExposureValue':float(ev)})

    def test_invalid_values_are_rejected(self):
        for ev in (-8.1,8.1,float('nan'),float('inf')):
            with self.subTest(ev=ev):
                with self.assertRaises(ValueError):
                    exposure_controls(self.camera,ev)

    def test_actual_camera_limits_are_respected(self):
        self.camera.camera_controls['ExposureValue'] = (-2.0,2.0,0.0)
        with self.assertRaises(ValueError):
            exposure_controls(self.camera,-3)

    def test_unsupported_camera_is_rejected(self):
        self.camera.camera_controls = {}
        with self.assertRaises(ValueError):
            exposure_controls(self.camera,-1)


if __name__ == '__main__':
    unittest.main()
