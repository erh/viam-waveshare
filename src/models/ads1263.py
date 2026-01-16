"""
ADS1263 ADC driver for Waveshare High-Precision AD HAT.

Based on Waveshare's ADS1263.py:
https://github.com/waveshareteam/High-Pricision_AD_HAT/blob/master/python/ADS1263.py

The ADS1263 is a 32-bit, precision, delta-sigma ADC with:
- ADC1: 32-bit resolution, up to 38.4kSPS
- ADC2: 24-bit resolution, up to 800SPS
- 10 single-ended or 5 differential inputs
"""

from typing import Dict, List, Optional
from .config import get_platform, RaspberryPi


# Gain settings for ADC1
GAIN = {
    "1": 0,
    "2": 1,
    "4": 2,
    "8": 3,
    "16": 4,
    "32": 5,
    "64": 6,
}

# Gain settings for ADC2
ADC2_GAIN = {
    "1": 0,
    "2": 1,
    "4": 2,
    "8": 3,
    "16": 4,
    "32": 5,
    "64": 6,
    "128": 7,
}

# Data rates for ADC1
DRATE = {
    "38400SPS": 0xF,
    "19200SPS": 0xE,
    "14400SPS": 0xD,
    "7200SPS": 0xC,
    "4800SPS": 0xB,
    "2400SPS": 0xA,
    "1200SPS": 0x9,
    "400SPS": 0x8,
    "100SPS": 0x7,
    "60SPS": 0x6,
    "50SPS": 0x5,
    "20SPS": 0x4,
    "16.6SPS": 0x3,
    "10SPS": 0x2,
    "5SPS": 0x1,
    "2.5SPS": 0x0,
}

# Data rates for ADC2
ADC2_DRATE = {
    "10SPS": 0,
    "100SPS": 1,
    "400SPS": 2,
    "800SPS": 3,
}

# Conversion delays
DELAY = {
    "0s": 0,
    "8.7us": 1,
    "17us": 2,
    "35us": 3,
    "169us": 4,
    "139us": 5,
    "278us": 6,
    "555us": 7,
    "1.1ms": 8,
    "2.2ms": 9,
    "4.4ms": 10,
    "8.8ms": 11,
}

# DAC voltage settings
DAC_VOLT = {
    "4.5V": 0b01001,
    "3.5V": 0b01000,
    "3V": 0b00111,
    "2.75V": 0b00110,
    "2.625V": 0b00101,
    "2.5625V": 0b00100,
    "2.53125V": 0b00011,
    "2.515625V": 0b00010,
    "2.5078125V": 0b00001,
    "2.5V": 0b00000,
    "2.4921875V": 0b10001,
    "2.484375V": 0b10010,
    "2.46875V": 0b10011,
    "2.4375V": 0b10100,
    "2.375V": 0b10101,
    "2.25V": 0b10110,
    "2V": 0b10111,
    "1.5V": 0b11000,
    "0.5V": 0b11001,
}

# Register addresses
_REG = {
    "ID": 0,
    "POWER": 1,
    "INTERFACE": 2,
    "MODE0": 3,
    "MODE1": 4,
    "MODE2": 5,
    "INPMUX": 6,
    "OFCAL0": 7,
    "OFCAL1": 8,
    "OFCAL2": 9,
    "FSCAL0": 10,
    "FSCAL1": 11,
    "FSCAL2": 12,
    "IDACMUX": 13,
    "IDACMAG": 14,
    "REFMUX": 15,
    "TDACP": 16,
    "TDACN": 17,
    "GPIOCON": 18,
    "GPIODIR": 19,
    "GPIODAT": 20,
    "ADC2CFG": 21,
    "ADC2MUX": 22,
    "ADC2OFC0": 23,
    "ADC2OFC1": 24,
    "ADC2FSC0": 25,
    "ADC2FSC1": 26,
}

# Commands
_CMD = {
    "RESET": 0x06,
    "START1": 0x08,
    "STOP1": 0x0A,
    "START2": 0x0C,
    "STOP2": 0x0E,
    "RDATA1": 0x12,
    "RDATA2": 0x14,
    "SYOCAL1": 0x16,
    "SYGCAL1": 0x17,
    "SFOCAL1": 0x19,
    "SYOCAL2": 0x1B,
    "SYGCAL2": 0x1C,
    "SFOCAL2": 0x1E,
    "RREG": 0x20,
    "WREG": 0x40,
}


class ADS1263:
    """
    Driver for the ADS1263 32-bit ADC.

    Attributes:
        ref_voltage: Reference voltage in volts (default 5.08V for the HAT)
        scan_mode: 0 for single-ended, 1 for differential mode
    """

    # GPIO HIGH/LOW constants
    GPIO_HIGH = 1
    GPIO_LOW = 0

    def __init__(
        self,
        ref_voltage: float = 5.08,
        platform: Optional[str] = None,
        rst_pin: Optional[int] = None,
        cs_pin: Optional[int] = None,
        drdy_pin: Optional[int] = None,
        spi_bus: int = 0,
        spi_device: int = 0,
    ):
        """
        Initialize the ADS1263 driver.

        Args:
            ref_voltage: Reference voltage in volts (default 5.08V)
            platform: Force platform ('raspberrypi' or 'jetson'), auto-detect if None
            rst_pin: Override reset pin (BCM numbering)
            cs_pin: Override chip select pin (BCM numbering)
            drdy_pin: Override data ready pin (BCM numbering)
            spi_bus: SPI bus number (default 0)
            spi_device: SPI device number (default 0)
        """
        self.ref_voltage = ref_voltage
        self._scan_mode = 1  # default to differential mode
        self._initialized = False

        # Hardware interface
        kwargs = {"spi_bus": spi_bus, "spi_device": spi_device}
        if rst_pin is not None:
            kwargs["rst_pin"] = rst_pin
        if cs_pin is not None:
            kwargs["cs_pin"] = cs_pin
        if drdy_pin is not None:
            kwargs["drdy_pin"] = drdy_pin

        self._hw = get_platform(platform, **kwargs)
        self._rst_pin = self._hw.RST_PIN
        self._cs_pin = self._hw.CS_PIN
        self._drdy_pin = self._hw.DRDY_PIN

    def _reset(self) -> None:
        """Hardware reset the ADC."""
        self._hw.digital_write(self._rst_pin, self.GPIO_HIGH)
        self._hw.delay_ms(200)
        self._hw.digital_write(self._rst_pin, self.GPIO_LOW)
        self._hw.delay_ms(200)
        self._hw.digital_write(self._rst_pin, self.GPIO_HIGH)
        self._hw.delay_ms(200)

    def _write_cmd(self, cmd: int) -> None:
        """Send a command to the ADC."""
        self._hw.digital_write(self._cs_pin, self.GPIO_LOW)
        self._hw.spi_writebyte([cmd])
        self._hw.digital_write(self._cs_pin, self.GPIO_HIGH)

    def _write_reg(self, reg: int, data: int) -> None:
        """Write to a register."""
        self._hw.digital_write(self._cs_pin, self.GPIO_LOW)
        self._hw.spi_writebyte([_CMD["WREG"] | reg, 0x00, data])
        self._hw.digital_write(self._cs_pin, self.GPIO_HIGH)

    def _read_reg(self, reg: int) -> int:
        """Read from a register."""
        self._hw.digital_write(self._cs_pin, self.GPIO_LOW)
        self._hw.spi_writebyte([_CMD["RREG"] | reg, 0x00])
        data = self._hw.spi_readbytes(1)
        self._hw.digital_write(self._cs_pin, self.GPIO_HIGH)
        return data[0]

    def _checksum(self, val: int, crc: int) -> int:
        """Verify checksum of received data."""
        checksum = 0
        mask = 0xFF
        while val:
            checksum += val & mask
            val = val >> 8
        checksum += 0x9B
        return (checksum & 0xFF) ^ crc

    def _wait_drdy(self, timeout_iterations: int = 400000) -> bool:
        """Wait for data ready signal."""
        for _ in range(timeout_iterations):
            if self._hw.digital_read(self._drdy_pin) == 0:
                return True
        return False

    def read_chip_id(self) -> int:
        """Read and return the chip ID."""
        return self._read_reg(_REG["ID"]) >> 5

    def set_mode(self, differential: bool) -> None:
        """
        Set the scan mode.

        Args:
            differential: True for differential mode, False for single-ended
        """
        self._scan_mode = 1 if differential else 0

    def _config_adc1(self, gain: int, drate: int) -> None:
        """Configure ADC1."""
        # MODE2: PGA bypass enabled, gain, data rate
        mode2 = 0x80 | (gain << 4) | drate
        self._write_reg(_REG["MODE2"], mode2)

        # REFMUX: Use internal 2.5V reference
        refmux = 0x24
        self._write_reg(_REG["REFMUX"], refmux)

        # MODE0: Conversion delay
        mode0 = DELAY["35us"]
        self._write_reg(_REG["MODE0"], mode0)

        # MODE1: Digital filter and other settings
        mode1 = 0x84
        self._write_reg(_REG["MODE1"], mode1)

    def _config_adc2(self, gain: int, drate: int) -> None:
        """Configure ADC2."""
        # ADC2CFG: Configure ADC2
        adc2cfg = 0x20 | (drate << 6) | gain
        self._write_reg(_REG["ADC2CFG"], adc2cfg)

        # MODE0: Conversion delay
        mode0 = DELAY["35us"]
        self._write_reg(_REG["MODE0"], mode0)

    def _set_channel(self, channel: int) -> None:
        """Set single-ended channel for ADC1."""
        if channel > 10:
            raise ValueError("Channel must be 0-10")
        inpmux = (channel << 4) | 0x0A  # positive input = channel, negative = AINCOM
        self._write_reg(_REG["INPMUX"], inpmux)

    def _set_channel_adc2(self, channel: int) -> None:
        """Set single-ended channel for ADC2."""
        if channel > 10:
            raise ValueError("Channel must be 0-10")
        inpmux = (channel << 4) | 0x0A
        self._write_reg(_REG["ADC2MUX"], inpmux)

    def _set_diff_channel(self, channel: int) -> None:
        """Set differential channel pair for ADC1."""
        if channel > 4:
            raise ValueError("Differential channel must be 0-4")
        pairs = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9)]
        pos, neg = pairs[channel]
        inpmux = (pos << 4) | neg
        self._write_reg(_REG["INPMUX"], inpmux)

    def _set_diff_channel_adc2(self, channel: int) -> None:
        """Set differential channel pair for ADC2."""
        if channel > 4:
            raise ValueError("Differential channel must be 0-4")
        pairs = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9)]
        pos, neg = pairs[channel]
        inpmux = (pos << 4) | neg
        self._write_reg(_REG["ADC2MUX"], inpmux)

    def init_adc1(self, data_rate: str = "14400SPS") -> bool:
        """
        Initialize ADC1.

        Args:
            data_rate: Data rate string (e.g., "14400SPS", "400SPS")

        Returns:
            True if initialization successful
        """
        if self._hw.module_init() != 0:
            return False

        self._reset()

        chip_id = self.read_chip_id()
        if chip_id != 0x01:
            return False

        self._write_cmd(_CMD["STOP1"])
        self._config_adc1(GAIN["1"], DRATE[data_rate])
        self._write_cmd(_CMD["START1"])
        self._initialized = True
        return True

    def init_adc2(self, data_rate: str = "100SPS") -> bool:
        """
        Initialize ADC2.

        Args:
            data_rate: Data rate string (e.g., "100SPS", "400SPS")

        Returns:
            True if initialization successful
        """
        if self._hw.module_init() != 0:
            return False

        self._reset()

        chip_id = self.read_chip_id()
        if chip_id != 0x01:
            return False

        self._write_cmd(_CMD["STOP2"])
        self._config_adc2(ADC2_GAIN["1"], ADC2_DRATE[data_rate])
        self._initialized = True
        return True

    def _read_adc1_data(self) -> int:
        """Read raw data from ADC1."""
        self._hw.digital_write(self._cs_pin, self.GPIO_LOW)

        # Wait for valid data
        while True:
            self._hw.spi_writebyte([_CMD["RDATA1"]])
            status = self._hw.spi_readbytes(1)[0]
            if status & 0x40:
                break

        buf = self._hw.spi_readbytes(5)
        self._hw.digital_write(self._cs_pin, self.GPIO_HIGH)

        # Combine bytes into 32-bit value
        value = ((buf[0] << 24) & 0xFF000000) | \
                ((buf[1] << 16) & 0x00FF0000) | \
                ((buf[2] << 8) & 0x0000FF00) | \
                (buf[3] & 0x000000FF)

        crc = buf[4]
        if self._checksum(value, crc) != 0:
            raise IOError("ADC1 data checksum error")

        return value

    def _read_adc2_data(self) -> int:
        """Read raw data from ADC2."""
        self._hw.digital_write(self._cs_pin, self.GPIO_LOW)

        # Wait for valid data
        while True:
            self._hw.spi_writebyte([_CMD["RDATA2"]])
            status = self._hw.spi_readbytes(1)[0]
            if status & 0x80:
                break

        buf = self._hw.spi_readbytes(5)
        self._hw.digital_write(self._cs_pin, self.GPIO_HIGH)

        # Combine bytes into 24-bit value
        value = ((buf[0] << 16) & 0xFF0000) | \
                ((buf[1] << 8) & 0x00FF00) | \
                (buf[2] & 0x0000FF)

        crc = buf[4]
        if self._checksum(value, crc) != 0:
            raise IOError("ADC2 data checksum error")

        return value

    def get_channel_value(self, channel: int) -> int:
        """
        Get raw ADC1 value for a channel.

        Args:
            channel: Channel number (0-10 for single-ended, 0-4 for differential)

        Returns:
            Raw 32-bit ADC value
        """
        if self._scan_mode == 0:
            if channel > 10:
                raise ValueError("Single-ended channel must be 0-10")
            self._set_channel(channel)
        else:
            if channel > 4:
                raise ValueError("Differential channel must be 0-4")
            self._set_diff_channel(channel)

        if not self._wait_drdy():
            raise TimeoutError("ADC data ready timeout")

        return self._read_adc1_data()

    def get_channel_value_adc2(self, channel: int) -> int:
        """
        Get raw ADC2 value for a channel.

        Args:
            channel: Channel number (0-10 for single-ended, 0-4 for differential)

        Returns:
            Raw 24-bit ADC value
        """
        if self._scan_mode == 0:
            if channel > 10:
                raise ValueError("Single-ended channel must be 0-10")
            self._set_channel_adc2(channel)
        else:
            if channel > 4:
                raise ValueError("Differential channel must be 0-4")
            self._set_diff_channel_adc2(channel)

        self._write_cmd(_CMD["START2"])
        return self._read_adc2_data()

    def get_voltage(self, channel: int) -> float:
        """
        Get voltage reading from ADC1.

        Args:
            channel: Channel number

        Returns:
            Voltage in volts
        """
        raw = self.get_channel_value(channel)

        # Check sign bit for negative values
        if raw >> 31 == 1:
            voltage = self.ref_voltage * 2 - raw * self.ref_voltage / 0x80000000
            return -voltage
        else:
            return raw * self.ref_voltage / 0x7FFFFFFF

    def get_voltage_adc2(self, channel: int) -> float:
        """
        Get voltage reading from ADC2.

        Args:
            channel: Channel number

        Returns:
            Voltage in volts
        """
        raw = self.get_channel_value_adc2(channel)

        # Check sign bit for negative values (24-bit)
        if raw >> 23 == 1:
            voltage = self.ref_voltage * 2 - raw * self.ref_voltage / 0x800000
            return -voltage
        else:
            return raw * self.ref_voltage / 0x7FFFFF

    def get_all_channels(self, channels: List[int]) -> Dict[int, float]:
        """
        Read voltage from multiple channels using ADC1.

        Args:
            channels: List of channel numbers to read

        Returns:
            Dictionary mapping channel number to voltage
        """
        results = {}
        for channel in channels:
            results[channel] = self.get_voltage(channel)
        return results

    def get_all_channels_adc2(self, channels: List[int]) -> Dict[int, float]:
        """
        Read voltage from multiple channels using ADC2.

        Args:
            channels: List of channel numbers to read

        Returns:
            Dictionary mapping channel number to voltage
        """
        results = {}
        for channel in channels:
            results[channel] = self.get_voltage_adc2(channel)
            self._write_cmd(_CMD["STOP2"])
            self._hw.delay_ms(20)
        return results

    def rtd_test(self) -> float:
        """
        Perform RTD (Resistance Temperature Detector) measurement.

        Returns:
            Raw ADC value for RTD calculation
        """
        delay = DELAY["8.8ms"]
        gain = GAIN["1"]
        drate = DRATE["20SPS"]

        self._write_reg(_REG["MODE0"], delay)
        self._hw.delay_ms(1)

        # IDACMUX: Configure current source
        idacmux = (0x0A << 4) | 0x03
        self._write_reg(_REG["IDACMUX"], idacmux)
        self._hw.delay_ms(1)

        # IDACMAG: Set current magnitude
        idacmag = (0x03 << 4) | 0x03
        self._write_reg(_REG["IDACMAG"], idacmag)
        self._hw.delay_ms(1)

        mode2 = (gain << 4) | drate
        self._write_reg(_REG["MODE2"], mode2)
        self._hw.delay_ms(1)

        # INPMUX: Set input multiplexer
        inpmux = (0x07 << 4) | 0x06
        self._write_reg(_REG["INPMUX"], inpmux)
        self._hw.delay_ms(1)

        # REFMUX: Set reference multiplexer
        refmux = (0x03 << 3) | 0x03
        self._write_reg(_REG["REFMUX"], refmux)
        self._hw.delay_ms(1)

        self._write_cmd(_CMD["START1"])
        self._hw.delay_ms(10)

        if not self._wait_drdy():
            raise TimeoutError("RTD data ready timeout")

        value = self._read_adc1_data()
        self._write_cmd(_CMD["STOP1"])

        return value

    def calculate_rtd_temperature(self, raw_value: int, r_ref: float = 2000.0) -> float:
        """
        Calculate temperature from RTD raw value.

        Args:
            raw_value: Raw ADC value from rtd_test()
            r_ref: Reference resistance in ohms (default 2000)

        Returns:
            Temperature in Celsius (for PT100 sensor)
        """
        # Calculate resistance
        resistance = raw_value / 2147483647.0 * 2.0 * r_ref

        # PT100 calculation
        temperature = (resistance / 100.0 - 1.0) / 0.00385
        return temperature

    def set_dac(self, positive: bool, enable: bool, voltage: str = "3V") -> None:
        """
        Control the DAC output.

        Args:
            positive: True for TDACP, False for TDACN
            enable: True to enable, False to disable
            voltage: Voltage setting from DAC_VOLT keys
        """
        reg = _REG["TDACP"] if positive else _REG["TDACN"]

        if enable:
            value = DAC_VOLT[voltage] | 0x80
        else:
            value = 0x00

        self._write_reg(reg, value)

    def exit(self) -> None:
        """Clean up and release hardware resources."""
        if self._initialized:
            self._hw.module_exit()
            self._initialized = False
