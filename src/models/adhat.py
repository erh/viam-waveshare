"""
Viam sensor component for Waveshare High-Precision AD HAT.

This module wraps the ADS1263 32-bit ADC for use with Viam's modular sensor interface.
"""

from typing import Any, ClassVar, Dict, List, Mapping, Optional, Sequence, Tuple

from typing_extensions import Self
from viam.components.sensor import Sensor
from viam.logging import getLogger
from viam.proto.app.robot import ComponentConfig
from viam.proto.common import Geometry, ResourceName
from viam.resource.base import ResourceBase
from viam.resource.easy_resource import EasyResource
from viam.resource.types import Model, ModelFamily
from viam.utils import SensorReading, ValueTypes, struct_to_dict

from .ads1263 import ADS1263, DRATE, ADC2_DRATE


LOGGER = getLogger(__name__)


class Adhat(Sensor, EasyResource):
    """
    Waveshare High-Precision AD HAT sensor component.

    This sensor provides voltage readings from the ADS1263 32-bit ADC.

    Configuration attributes:
        channels: List of channel numbers to read (default: [0, 1, 2, 3, 4])
        differential: Use differential mode (default: true)
        data_rate: ADC1 data rate (default: "400SPS")
        ref_voltage: Reference voltage in volts (default: 5.08)
        use_adc2: Use ADC2 instead of ADC1 (default: false)
        adc2_data_rate: ADC2 data rate (default: "100SPS")
        platform: Force platform ("raspberrypi" or "jetson", auto-detect if not set)
        rst_pin: Override reset GPIO pin (BCM numbering)
        cs_pin: Override chip select GPIO pin (BCM numbering)
        drdy_pin: Override data ready GPIO pin (BCM numbering)
        spi_bus: SPI bus number (default: 0)
        spi_device: SPI device number (default: 0)
    """

    MODEL: ClassVar[Model] = Model(ModelFamily("erh", "viam-waveshare"), "adhat")

    _adc: Optional[ADS1263] = None
    _channels: List[int] = []
    _use_adc2: bool = False

    @classmethod
    def new(
        cls, config: ComponentConfig, dependencies: Mapping[ResourceName, ResourceBase]
    ) -> Self:
        """Create a new instance of this sensor component."""
        sensor = super().new(config, dependencies)
        sensor.reconfigure(config, dependencies)
        return sensor

    @classmethod
    def validate_config(
        cls, config: ComponentConfig
    ) -> Tuple[Sequence[str], Sequence[str]]:
        """Validate the configuration."""
        attrs = struct_to_dict(config.attributes) if config.attributes else {}

        # Validate channels
        channels = attrs.get("channels", [0, 1, 2, 3, 4])
        if not isinstance(channels, list):
            raise ValueError("'channels' must be a list of integers")

        differential = attrs.get("differential", True)
        max_channel = 4 if differential else 10

        for ch in channels:
            if not isinstance(ch, (int, float)) or int(ch) < 0 or int(ch) > max_channel:
                raise ValueError(
                    f"Channel must be 0-{max_channel} (got {ch}), "
                    f"{'differential' if differential else 'single-ended'} mode"
                )

        # Validate data rate
        data_rate = attrs.get("data_rate", "400SPS")
        if data_rate not in DRATE:
            raise ValueError(
                f"Invalid data_rate '{data_rate}'. Valid options: {list(DRATE.keys())}"
            )

        # Validate ADC2 data rate
        adc2_data_rate = attrs.get("adc2_data_rate", "100SPS")
        if adc2_data_rate not in ADC2_DRATE:
            raise ValueError(
                f"Invalid adc2_data_rate '{adc2_data_rate}'. "
                f"Valid options: {list(ADC2_DRATE.keys())}"
            )

        # Validate ref_voltage
        ref_voltage = attrs.get("ref_voltage", 5.08)
        if not isinstance(ref_voltage, (int, float)) or ref_voltage <= 0:
            raise ValueError("'ref_voltage' must be a positive number")

        return [], []

    def reconfigure(
        self, config: ComponentConfig, dependencies: Mapping[ResourceName, ResourceBase]
    ) -> None:
        """Reconfigure the sensor with new settings."""
        attrs = struct_to_dict(config.attributes) if config.attributes else {}

        # Clean up existing ADC
        if self._adc is not None:
            try:
                self._adc.exit()
            except Exception as e:
                self.logger.warning(f"Error closing existing ADC: {e}")
            self._adc = None

        # Parse configuration
        self._channels = [int(ch) for ch in attrs.get("channels", [0, 1, 2, 3, 4])]
        differential = attrs.get("differential", True)
        data_rate = attrs.get("data_rate", "400SPS")
        ref_voltage = attrs.get("ref_voltage", 5.08)
        self._use_adc2 = attrs.get("use_adc2", False)
        adc2_data_rate = attrs.get("adc2_data_rate", "100SPS")
        platform = attrs.get("platform")
        rst_pin = attrs.get("rst_pin")
        cs_pin = attrs.get("cs_pin")
        drdy_pin = attrs.get("drdy_pin")
        spi_bus = int(attrs.get("spi_bus", 0))
        spi_device = int(attrs.get("spi_device", 0))

        # Initialize ADC
        self._adc = ADS1263(
            ref_voltage=ref_voltage,
            platform=platform,
            rst_pin=int(rst_pin) if rst_pin is not None else None,
            cs_pin=int(cs_pin) if cs_pin is not None else None,
            drdy_pin=int(drdy_pin) if drdy_pin is not None else None,
            spi_bus=spi_bus,
            spi_device=spi_device,
        )

        self._adc.set_mode(differential)

        if self._use_adc2:
            if not self._adc.init_adc2(adc2_data_rate):
                raise RuntimeError("Failed to initialize ADC2")
            self.logger.info(
                f"Initialized ADC2 with data_rate={adc2_data_rate}, "
                f"channels={self._channels}, differential={differential}"
            )
        else:
            if not self._adc.init_adc1(data_rate):
                raise RuntimeError("Failed to initialize ADC1")
            self.logger.info(
                f"Initialized ADC1 with data_rate={data_rate}, "
                f"channels={self._channels}, differential={differential}"
            )

    async def get_readings(
        self,
        *,
        extra: Optional[Mapping[str, Any]] = None,
        timeout: Optional[float] = None,
        **kwargs
    ) -> Mapping[str, SensorReading]:
        """
        Get voltage readings from the configured channels.

        Returns:
            Dictionary with channel readings, e.g.:
            {
                "channel_0": 2.54,
                "channel_1": 1.23,
                ...
            }
        """
        if self._adc is None:
            raise RuntimeError("ADC not initialized")

        readings: Dict[str, SensorReading] = {}

        try:
            if self._use_adc2:
                voltages = self._adc.get_all_channels_adc2(self._channels)
            else:
                voltages = self._adc.get_all_channels(self._channels)

            for channel, voltage in voltages.items():
                readings[f"channel_{channel}"] = voltage

        except Exception as e:
            self.logger.error(f"Error reading ADC: {e}")
            raise

        return readings

    async def do_command(
        self,
        command: Mapping[str, ValueTypes],
        *,
        timeout: Optional[float] = None,
        **kwargs
    ) -> Mapping[str, ValueTypes]:
        """
        Execute a custom command.

        Supported commands:
            - {"get_chip_id": {}} - Returns the chip ID
            - {"read_channel": {"channel": <int>}} - Read a specific channel
            - {"read_channel_raw": {"channel": <int>}} - Read raw ADC value
            - {"set_dac": {"positive": <bool>, "enable": <bool>, "voltage": <str>}} - Control DAC
            - {"rtd_test": {}} - Perform RTD measurement
            - {"rtd_temperature": {"r_ref": <float>}} - Get RTD temperature
        """
        if self._adc is None:
            raise RuntimeError("ADC not initialized")

        result: Dict[str, ValueTypes] = {}

        if "get_chip_id" in command:
            result["chip_id"] = self._adc.read_chip_id()

        elif "read_channel" in command:
            args = command["read_channel"]
            if isinstance(args, dict):
                channel = int(args.get("channel", 0))
            else:
                channel = 0

            if self._use_adc2:
                result["voltage"] = self._adc.get_voltage_adc2(channel)
            else:
                result["voltage"] = self._adc.get_voltage(channel)
            result["channel"] = channel

        elif "read_channel_raw" in command:
            args = command["read_channel_raw"]
            if isinstance(args, dict):
                channel = int(args.get("channel", 0))
            else:
                channel = 0

            if self._use_adc2:
                result["raw_value"] = self._adc.get_channel_value_adc2(channel)
            else:
                result["raw_value"] = self._adc.get_channel_value(channel)
            result["channel"] = channel

        elif "set_dac" in command:
            args = command["set_dac"]
            if isinstance(args, dict):
                positive = bool(args.get("positive", True))
                enable = bool(args.get("enable", True))
                voltage = str(args.get("voltage", "3V"))
                self._adc.set_dac(positive, enable, voltage)
                result["status"] = "ok"
            else:
                raise ValueError("set_dac requires a dict with 'positive', 'enable', and 'voltage' keys")

        elif "rtd_test" in command:
            raw_value = self._adc.rtd_test()
            result["raw_value"] = raw_value

        elif "rtd_temperature" in command:
            args = command["rtd_temperature"]
            r_ref = 2000.0
            if isinstance(args, dict):
                r_ref = float(args.get("r_ref", 2000.0))

            raw_value = self._adc.rtd_test()
            temperature = self._adc.calculate_rtd_temperature(raw_value, r_ref)
            result["temperature"] = temperature
            result["raw_value"] = raw_value

        else:
            raise ValueError(
                f"Unknown command. Supported: get_chip_id, read_channel, "
                f"read_channel_raw, set_dac, rtd_test, rtd_temperature"
            )

        return result

    async def get_geometries(
        self, *, extra: Optional[Dict[str, Any]] = None, timeout: Optional[float] = None
    ) -> Sequence[Geometry]:
        """Return the geometries of the sensor (not applicable for this sensor)."""
        return []

    async def close(self) -> None:
        """Clean up resources when the sensor is closed."""
        if self._adc is not None:
            try:
                self._adc.exit()
            except Exception as e:
                self.logger.warning(f"Error closing ADC: {e}")
            self._adc = None
