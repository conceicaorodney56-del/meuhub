from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class OpenRGBDevice:
    index: int
    name: str
    zone_count: int
    led_count: int
    metadata: dict[str, Any] = field(default_factory=dict)


class OpenRGBClient:
    def __init__(self, host: str = "127.0.0.1", port: int = 6742) -> None:
        self.host = host
        self.port = port
        self._client = None

    def _connect(self):
        if self._client is not None:
            return self._client

        from openrgb import OpenRGB
        from openrgb.utils import SDKClientVersion, ClientMode

        self._client = OpenRGB(
            self.host,
            self.port,
            sdk_version=SDKClientVersion.V3,
            client_mode=ClientMode.CLIENT,
        )
        return self._client

    def list_devices(self) -> list[OpenRGBDevice]:
        client = self._connect()
        devices: list[OpenRGBDevice] = []
        for index, device in enumerate(client.devices):
            led_count = sum(len(zone.leds) for zone in device.zones)
            metadata = {
                "type": device.type.name if hasattr(device.type, "name") else str(device.type),
                "vendor": getattr(device, "vendor", None),
                "description": getattr(device, "description", None),
            }
            devices.append(
                OpenRGBDevice(
                    index=index,
                    name=device.name,
                    zone_count=len(device.zones),
                    led_count=led_count,
                    metadata={k: v for k, v in metadata.items() if v},
                )
            )
        return devices

    def set_static_color(self, device_index: int, red: int, green: int, blue: int) -> None:
        from openrgb.utils import RGBColor

        client = self._connect()
        device = client.devices[device_index]

        for index, mode in enumerate(device.modes):
            name = mode.name.lower()
            if any(keyword in name for keyword in ("static", "direct", "custom", "fixed")):
                device.set_mode(index)
                break

        device.set_color(RGBColor(red, green, blue))
