
import argparse
import time
from smbus2 import SMBus


I2C_BUS = 1
ADDRESS = 0x40

MODE1 = 0x00
MODE2 = 0x01
PRE_SCALE = 0xFE
LED0_ON_L = 0x06

PWM_FREQ = 50


def initialize(bus):
    # Disable all channel outputs before initialization.
    for channel in range(16):
        reg = LED0_ON_L + 4 * channel
        bus.write_byte_data(ADDRESS, reg + 3, 0x10)

    # Sleep mode
    bus.write_byte_data(ADDRESS, MODE1, 0x10)

    # Push-pull output mode
    bus.write_byte_data(ADDRESS, MODE2, 0x04)

    prescale = round(
        25_000_000 / (4096 * PWM_FREQ)
    ) - 1

    bus.write_byte_data(
        ADDRESS, PRE_SCALE, prescale
    )

    # Wake oscillator and enable auto-increment.
    bus.write_byte_data(ADDRESS, MODE1, 0x20)

    time.sleep(0.01)

    print("PCA9685 initialized")
    print("PWM frequency:", PWM_FREQ, "Hz")
    print("Prescale:", prescale)


def set_pulse(bus, channel, pulse_us):
    # Restrict this bench test to a narrow range.
    if not 1450 <= pulse_us <= 1550:
        raise ValueError("Pulse outside test range")

    ticks = round(
        pulse_us * PWM_FREQ * 4096 / 1_000_000
    )

    reg = LED0_ON_L + 4 * channel

    bus.write_i2c_block_data(
        ADDRESS,
        reg,
        [
            0,
            0,
            ticks & 0xFF,
            (ticks >> 8) & 0x0F,
        ],
    )

    print(
        f"Channel={channel}, "
        f"Pulse={pulse_us} us, "
        f"Ticks={ticks}"
    )


def disable_channel(bus, channel):
    reg = LED0_ON_L + 4 * channel

    bus.write_byte_data(
        ADDRESS, reg + 3, 0x10
    )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--channel",
        type=int,
        choices=[14, 15],
        required=True,
    )

    args = parser.parse_args()

    with SMBus(I2C_BUS) as bus:
        try:
            initialize(bus)

            print("Starting isolated servo test")

            for pulse in [
                1500,
                1450,
                1500,
                1550,
                1500,
            ]:
                set_pulse(
                    bus, args.channel, pulse
                )
                time.sleep(2)

        except KeyboardInterrupt:
            print("Interrupted")

        finally:
            disable_channel(bus, args.channel)
            print("PWM output disabled")


if __name__ == "__main__":
    main()
