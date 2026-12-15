"""PID control of servo pulse change rate; no hardware dependencies."""


class PIDAxis:
    def __init__(self, kp, ki=0.0, kd=0.0, *, deadband_px=12,
                 max_rate_us_s=150.0, derivative_tau_s=0.1):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.deadband_px = deadband_px
        self.max_rate_us_s = max_rate_us_s
        self.derivative_tau_s = derivative_tau_s
        self.reset()

    def reset(self):
        self.integral = 0.0
        self.previous_error = None
        self.filtered_derivative = 0.0
        self.p_term = self.i_term = self.d_term = self.rate = 0.0

    def step(self, pulse, error_px, half_size, direction, dt, bounds):
        """Return a bounded pulse command; signed terms and rate are in us/s."""
        lo, hi = bounds
        pulse = max(lo, min(hi, pulse))
        if dt <= 0 or abs(error_px) <= self.deadband_px:
            self.reset()
            return pulse

        error = error_px / half_size
        derivative = 0.0 if self.previous_error is None else (error - self.previous_error) / dt
        alpha = dt / (self.derivative_tau_s + dt)
        self.filtered_derivative += alpha * (derivative - self.filtered_derivative)
        self.p_term = direction * self.kp * error
        self.d_term = direction * self.kd * self.filtered_derivative

        proposed_integral = self.integral + error * dt if self.ki else 0.0
        proposed_rate = self.p_term + direction * self.ki * proposed_integral + self.d_term
        limited_rate = max(-self.max_rate_us_s, min(self.max_rate_us_s, proposed_rate))
        proposed_pulse = pulse + limited_rate * dt
        integral_push = direction * self.ki * error
        rate_blocked = ((proposed_rate > self.max_rate_us_s and integral_push > 0) or
                        (proposed_rate < -self.max_rate_us_s and integral_push < 0))
        travel_blocked = ((proposed_pulse >= hi and integral_push > 0) or
                          (proposed_pulse <= lo and integral_push < 0))
        # Freeze integration that would push farther into rate or travel saturation.
        if not (rate_blocked or travel_blocked):
            self.integral = proposed_integral

        self.i_term = direction * self.ki * self.integral
        velocity = max(-self.max_rate_us_s,
                       min(self.max_rate_us_s, self.p_term + self.i_term + self.d_term))
        command = max(lo, min(hi, pulse + velocity * dt))
        self.rate = (command - pulse) / dt
        self.previous_error = error
        return command
