import unittest

from src.pid_controller import PIDAxis


class PIDAxisTests(unittest.TestCase):
    def test_p_only_respects_direction_and_rate_limit(self):
        for direction, expected in ((1, 1805.0), (-1, 1795.0)):
            with self.subTest(direction=direction):
                controller = PIDAxis(300)
                command = controller.step(1800, 320, 320, direction, 1 / 30, (500, 2500))
                self.assertAlmostEqual(command, expected)
                self.assertAlmostEqual(abs(controller.rate), 150)

    def test_integral_builds_for_persistent_unsaturated_error(self):
        controller = PIDAxis(100, ki=20)
        pulse = controller.step(1500, 32, 320, 1, 0.1, (500, 2500))
        first_i = controller.i_term
        first_change = pulse - 1500
        next_pulse = controller.step(pulse, 32, 320, 1, 0.1, (500, 2500))
        self.assertGreater(controller.i_term, first_i)
        self.assertGreater(next_pulse - pulse, first_change)

    def test_rate_saturation_does_not_accumulate_integral(self):
        controller = PIDAxis(300, ki=100)
        for _ in range(100):
            controller.step(1500, 320, 320, 1, 0.1, (500, 2500))
        self.assertEqual(controller.integral, 0)
        self.assertAlmostEqual(controller.rate, 150)

    def test_travel_limits_block_integration_and_allow_return(self):
        for pulse, error, direction, limit in (
            (2499, 320, 1, 2500),
            (501, -320, 1, 500),
            (2499, -320, -1, 2500),
            (501, 320, -1, 500),
        ):
            with self.subTest(pulse=pulse, direction=direction):
                controller = PIDAxis(100, ki=100)
                command = controller.step(pulse, error, 320, direction, 0.1, (500, 2500))
                self.assertEqual(command, limit)
                for _ in range(20):
                    command = controller.step(command, error, 320, direction, 0.1, (500, 2500))
                self.assertEqual(controller.integral, 0)
                returned = controller.step(command, -error, 320, direction, 0.1, (500, 2500))
                self.assertNotEqual(returned, limit)

    def test_existing_integral_can_unwind_at_limit(self):
        controller = PIDAxis(1, ki=10)
        for _ in range(20):
            controller.step(1500, 32, 320, 1, 0.1, (500, 2500))
        previous = controller.integral
        controller.step(2500, 32, 320, 1, 0.1, (500, 2500))
        self.assertEqual(controller.integral, previous)
        controller.step(2500, -32, 320, 1, 0.1, (500, 2500))
        self.assertLess(controller.integral, previous)

    def test_derivative_is_filtered_and_has_no_first_sample_kick(self):
        filtered = PIDAxis(1, kd=2)
        unfiltered = PIDAxis(1, kd=2, derivative_tau_s=0)
        for controller in (filtered, unfiltered):
            controller.step(1500, 32, 320, 1, 0.1, (500, 2500))
            self.assertEqual(controller.d_term, 0)
            controller.step(1500, 64, 320, 1, 0.1, (500, 2500))
        self.assertGreater(filtered.d_term, 0)
        self.assertLess(filtered.d_term, unfiltered.d_term)

    def test_deadband_stops_command_and_resets_state(self):
        controller = PIDAxis(100, ki=10, kd=5)
        controller.step(1500, 32, 320, 1, 0.1, (500, 2500))
        self.assertGreater(controller.integral, 0)
        command = controller.step(1500, 12, 320, 1, 0.1, (500, 2500))
        self.assertEqual(command, 1500)
        self.assertEqual(controller.integral, 0)
        self.assertIsNone(controller.previous_error)
        self.assertEqual((controller.p_term, controller.i_term, controller.d_term, controller.rate), (0, 0, 0, 0))

    def test_reset_removes_history_before_reacquisition(self):
        controller = PIDAxis(100, ki=10, kd=5)
        controller.step(1500, 32, 320, 1, 0.1, (500, 2500))
        controller.step(1500, 64, 320, 1, 0.1, (500, 2500))
        controller.reset()
        fresh = PIDAxis(100, ki=10, kd=5)
        self.assertEqual(controller.step(1500, -64, 320, 1, 0.1, (500, 2500)),
                         fresh.step(1500, -64, 320, 1, 0.1, (500, 2500)))
        self.assertEqual(controller.d_term, 0)

    def test_zero_dt_holds_and_resets(self):
        controller = PIDAxis(100, ki=10, kd=5)
        controller.step(1500, 32, 320, 1, 0.1, (500, 2500))
        self.assertEqual(controller.step(1500, 64, 320, 1, 0, (500, 2500)), 1500)
        self.assertEqual(controller.integral, 0)

    def test_axes_keep_independent_state(self):
        pan = PIDAxis(100, ki=10)
        tilt = PIDAxis(100, ki=10)
        pan.step(1500, 32, 320, -1, 0.1, (500, 2500))
        self.assertGreater(pan.integral, 0)
        self.assertEqual(tilt.integral, 0)
        tilt.reset()
        self.assertGreater(pan.integral, 0)


if __name__ == '__main__':
    unittest.main()
