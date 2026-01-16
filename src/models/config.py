"""
Hardware abstraction layer for the Waveshare High-Precision AD HAT.
Supports Raspberry Pi and Jetson Nano platforms.

Based on Waveshare's config.py:
https://github.com/waveshareteam/High-Pricision_AD_HAT/blob/master/python/config.py
"""

import os
import time
from typing import List, Optional


class RaspberryPi:
    """Raspberry Pi hardware implementation."""

    RST_PIN = 18
    CS_PIN = 22
    DRDY_PIN = 17

    def __init__(self, rst_pin: Optional[int] = None, cs_pin: Optional[int] = None,
                 drdy_pin: Optional[int] = None, spi_bus: int = 0, spi_device: int = 0):
        import spidev
        import RPi.GPIO as GPIO

        self.GPIO = GPIO
        self.SPI = spidev.SpiDev(spi_bus, spi_device)

        if rst_pin is not None:
            self.RST_PIN = rst_pin
        if cs_pin is not None:
            self.CS_PIN = cs_pin
        if drdy_pin is not None:
            self.DRDY_PIN = drdy_pin

    def digital_write(self, pin: int, value: int) -> None:
        self.GPIO.output(pin, value)

    def digital_read(self, pin: int) -> int:
        return self.GPIO.input(pin)

    def delay_ms(self, delaytime: float) -> None:
        time.sleep(delaytime / 1000.0)

    def spi_writebyte(self, data: List[int]) -> None:
        self.SPI.writebytes(data)

    def spi_readbytes(self, length: int) -> List[int]:
        return self.SPI.readbytes(length)

    def module_init(self) -> int:
        self.GPIO.setmode(self.GPIO.BCM)
        self.GPIO.setwarnings(False)
        self.GPIO.setup(self.RST_PIN, self.GPIO.OUT)
        self.GPIO.setup(self.CS_PIN, self.GPIO.OUT)
        self.GPIO.setup(self.DRDY_PIN, self.GPIO.IN, pull_up_down=self.GPIO.PUD_UP)
        self.SPI.max_speed_hz = 2000000
        self.SPI.mode = 0b01
        return 0

    def module_exit(self) -> None:
        self.SPI.close()
        self.GPIO.output(self.RST_PIN, 0)
        self.GPIO.output(self.CS_PIN, 0)
        self.GPIO.cleanup([self.RST_PIN, self.CS_PIN, self.DRDY_PIN])


class JetsonNano:
    """Jetson Nano hardware implementation."""

    RST_PIN = 18
    CS_PIN = 22
    DRDY_PIN = 17

    def __init__(self, rst_pin: Optional[int] = None, cs_pin: Optional[int] = None,
                 drdy_pin: Optional[int] = None, spi_bus: int = 0, spi_device: int = 0):
        import spidev
        import Jetson.GPIO as GPIO

        self.GPIO = GPIO
        self.SPI = spidev.SpiDev(spi_bus, spi_device)

        if rst_pin is not None:
            self.RST_PIN = rst_pin
        if cs_pin is not None:
            self.CS_PIN = cs_pin
        if drdy_pin is not None:
            self.DRDY_PIN = drdy_pin

    def digital_write(self, pin: int, value: int) -> None:
        self.GPIO.output(pin, value)

    def digital_read(self, pin: int) -> int:
        return self.GPIO.input(pin)

    def delay_ms(self, delaytime: float) -> None:
        time.sleep(delaytime / 1000.0)

    def spi_writebyte(self, data: List[int]) -> None:
        self.SPI.writebytes(data)

    def spi_readbytes(self, length: int) -> List[int]:
        return self.SPI.readbytes(length)

    def module_init(self) -> int:
        self.GPIO.setmode(self.GPIO.BCM)
        self.GPIO.setwarnings(False)
        self.GPIO.setup(self.RST_PIN, self.GPIO.OUT)
        self.GPIO.setup(self.CS_PIN, self.GPIO.OUT)
        self.GPIO.setup(self.DRDY_PIN, self.GPIO.IN)
        self.SPI.max_speed_hz = 2000000
        self.SPI.mode = 0b01
        return 0

    def module_exit(self) -> None:
        self.SPI.close()
        self.GPIO.output(self.RST_PIN, 0)
        self.GPIO.cleanup()


def get_platform(platform: Optional[str] = None, **kwargs) -> RaspberryPi:
    """
    Get the appropriate hardware implementation for the current platform.

    Args:
        platform: Force a specific platform ('raspberrypi' or 'jetson').
                  If None, auto-detect based on hostname.
        **kwargs: Additional arguments passed to the hardware class
                  (rst_pin, cs_pin, drdy_pin, spi_bus, spi_device)

    Returns:
        Hardware implementation instance
    """
    if platform is None:
        hostname = os.popen("uname -n").read().strip().lower()
        if "jetson" in hostname:
            platform = "jetson"
        else:
            platform = "raspberrypi"

    if platform == "jetson":
        return JetsonNano(**kwargs)
    else:
        return RaspberryPi(**kwargs)
