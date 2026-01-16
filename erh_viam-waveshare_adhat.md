# Model erh:viam-waveshare:adhat

Viam sensor module for the Waveshare High-Precision AD HAT, featuring the ADS1263 32-bit ADC.

This module wraps the [Waveshare High-Precision AD HAT Python driver](https://github.com/waveshareteam/High-Pricision_AD_HAT/tree/master/python) for use with Viam.

## Features

- 32-bit precision ADC (ADC1) with up to 38.4kSPS
- 24-bit secondary ADC (ADC2) with up to 800SPS
- 10 single-ended or 5 differential input channels
- RTD (PT100) temperature measurement support
- DAC output control

## Configuration

The following attribute template can be used to configure this model:

```json
{
  "channels": [0, 1, 2, 3, 4],
  "differential": true,
  "data_rate": "400SPS",
  "ref_voltage": 5.08
}
```

### Attributes

| Name             | Type    | Inclusion | Default      | Description                                                   |
|------------------|---------|-----------|--------------|---------------------------------------------------------------|
| `channels`       | list    | Optional  | [0,1,2,3,4]  | List of channel numbers to read                               |
| `differential`   | bool    | Optional  | true         | Use differential mode (true) or single-ended (false)          |
| `data_rate`      | string  | Optional  | "400SPS"     | ADC1 sample rate                                               |
| `ref_voltage`    | float   | Optional  | 5.08         | Reference voltage in volts                                     |
| `use_adc2`       | bool    | Optional  | false        | Use ADC2 instead of ADC1                                       |
| `adc2_data_rate` | string  | Optional  | "100SPS"     | ADC2 sample rate (when use_adc2 is true)                       |
| `platform`       | string  | Optional  | auto-detect  | Force platform: "raspberrypi" or "jetson"                      |
| `rst_pin`        | int     | Optional  | 18           | Reset GPIO pin (BCM numbering)                                 |
| `cs_pin`         | int     | Optional  | 22           | Chip select GPIO pin (BCM numbering)                           |
| `drdy_pin`       | int     | Optional  | 17           | Data ready GPIO pin (BCM numbering)                            |
| `spi_bus`        | int     | Optional  | 0            | SPI bus number                                                 |
| `spi_device`     | int     | Optional  | 0            | SPI device number                                              |

### Data Rate Options

**ADC1** (32-bit): "2.5SPS", "5SPS", "10SPS", "16.6SPS", "20SPS", "50SPS", "60SPS", "100SPS", "400SPS", "1200SPS", "2400SPS", "4800SPS", "7200SPS", "14400SPS", "19200SPS", "38400SPS"

**ADC2** (24-bit): "10SPS", "100SPS", "400SPS", "800SPS"

### Channel Modes

- **Differential mode** (`differential: true`): Channels 0-4, each reading the difference between paired inputs (0-1, 2-3, 4-5, 6-7, 8-9)
- **Single-ended mode** (`differential: false`): Channels 0-10, each reading against AINCOM

### Example Configurations

**Basic differential mode (default):**
```json
{}
```

**Single-ended mode with specific channels:**
```json
{
  "channels": [0, 1, 2],
  "differential": false,
  "data_rate": "100SPS"
}
```

**High-speed sampling:**
```json
{
  "channels": [0],
  "data_rate": "14400SPS"
}
```

## DoCommand

### get_chip_id

Returns the chip ID to verify communication.

```json
{"get_chip_id": {}}
```

Response:
```json
{"chip_id": 1}
```

### read_channel

Read voltage from a specific channel.

```json
{"read_channel": {"channel": 0}}
```

Response:
```json
{"channel": 0, "voltage": 2.54}
```

### read_channel_raw

Read raw ADC value from a specific channel.

```json
{"read_channel_raw": {"channel": 0}}
```

Response:
```json
{"channel": 0, "raw_value": 1073741824}
```

### set_dac

Control the DAC output.

```json
{"set_dac": {"positive": true, "enable": true, "voltage": "3V"}}
```

Voltage options: "0.5V", "1.5V", "2V", "2.25V", "2.375V", "2.4375V", "2.46875V", "2.484375V", "2.4921875V", "2.5V", "2.5078125V", "2.515625V", "2.53125V", "2.5625V", "2.625V", "2.75V", "3V", "3.5V", "4.5V"

### rtd_test

Perform RTD (Resistance Temperature Detector) measurement.

```json
{"rtd_test": {}}
```

Response:
```json
{"raw_value": 1234567890}
```

### rtd_temperature

Get temperature from RTD sensor (PT100).

```json
{"rtd_temperature": {"r_ref": 2000.0}}
```

Response:
```json
{"temperature": 25.3, "raw_value": 1234567890}
```
