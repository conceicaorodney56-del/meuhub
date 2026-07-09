from __future__ import annotations

import platform
import re
import subprocess
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class RgbProtocol(str, Enum):
    ARGB = "argb"  # Addressable RGB, 5V, 3-pin
    RGB = "rgb"  # Standard RGB, 12V, 4-pin
    UNKNOWN = "unknown"


class ConnectionType(str, Enum):
    MOTHERBOARD_HEADER = "motherboard_header"
    USB_HUB = "usb_hub"
    PROPRIETARY = "proprietary"
    UNKNOWN = "unknown"


@dataclass
class DetectedDevice:
    id: str
    name: str
    protocol: RgbProtocol
    connection: ConnectionType
    zone_count: int
    led_count: int
    controllable: bool
    source: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class MotherboardInfo:
    manufacturer: str | None
    product: str | None
    version: str | None


@dataclass
class ScanResult:
    platform: str
    motherboard: MotherboardInfo
    openrgb_available: bool
    openrgb_error: str | None
    devices: list[DetectedDevice]
    recommended_protocol: RgbProtocol | None
    scan_notes: list[str]


ARGB_KEYWORDS = (
    "argb",
    "addressable",
    "5v",
    "ws2812",
    "sk6812",
    "digital",
    "d-led",
    "jrainbow",
    "aura sync",
    "polychrome",
    "fusion",
)
RGB_KEYWORDS = (
    "rgb",
    "12v",
    "analog",
    "non-addressable",
    "4-pin",
    "5050",
)
MOTHERBOARD_KEYWORDS = (
    "motherboard",
    "mainboard",
    "onboard",
    "header",
    "asus",
    "msi",
    "gigabyte",
    "asrock",
    "header",
)
USB_KEYWORDS = ("usb", "hub", "controller", "bridge")
PROPRIETARY_KEYWORDS = (
    "corsair",
    "nzxt",
    "razer",
    "cooler master",
    "thermaltake",
    "lian li",
    "deepcool",
    "hyte",
)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip())


def infer_protocol(name: str, metadata: dict[str, Any] | None = None) -> RgbProtocol:
    text = _normalize(name)
    if metadata:
        for value in metadata.values():
            if isinstance(value, str):
                text += " " + _normalize(value)

    argb_score = sum(1 for kw in ARGB_KEYWORDS if kw in text)
    rgb_score = sum(1 for kw in RGB_KEYWORDS if kw in text)

    if "argb" in text or "addressable" in text or "5v" in text:
        argb_score += 2
    if "12v" in text and "argb" not in text:
        rgb_score += 2

    if argb_score > rgb_score:
        return RgbProtocol.ARGB
    if rgb_score > argb_score:
        return RgbProtocol.RGB
    return RgbProtocol.UNKNOWN


def infer_connection(name: str, device_type: str | None = None) -> ConnectionType:
    text = _normalize(f"{name} {device_type or ''}")

    if any(kw in text for kw in USB_KEYWORDS):
        return ConnectionType.USB_HUB
    if any(kw in text for kw in MOTHERBOARD_KEYWORDS):
        return ConnectionType.MOTHERBOARD_HEADER
    if any(kw in text for kw in PROPRIETARY_KEYWORDS):
        return ConnectionType.PROPRIETARY
    return ConnectionType.UNKNOWN


class HardwareScanner:
    def scan(self) -> ScanResult:
        notes: list[str] = []
        motherboard = self._read_motherboard()
        devices: list[DetectedDevice] = []
        openrgb_available = False
        openrgb_error: str | None = None

        try:
            from .openrgb_client import OpenRGBClient

            client = OpenRGBClient()
            openrgb_devices = client.list_devices()
            openrgb_available = True
            for index, device in enumerate(openrgb_devices):
                protocol = infer_protocol(device.name, device.metadata)
                connection = infer_connection(device.name, device.metadata.get("type"))
                devices.append(
                    DetectedDevice(
                        id=f"openrgb-{index}",
                        name=device.name,
                        protocol=protocol,
                        connection=connection,
                        zone_count=device.zone_count,
                        led_count=device.led_count,
                        controllable=True,
                        source="openrgb",
                        metadata=device.metadata,
                    )
                )
        except Exception as exc:  # noqa: BLE001 - surface scan errors to UI
            openrgb_error = str(exc)
            notes.append(
                "OpenRGB não detectado. Instale e inicie o OpenRGB em modo servidor "
                "(Settings → Server → Start Server)."
            )

        if not devices:
            notes.append(
                "Nenhum dispositivo RGB encontrado. Verifique se as ventoinhas estão "
                "conectadas em um header ARGB/RGB da placa-mãe."
            )

        recommended = self._recommend_protocol(devices)
        if recommended == RgbProtocol.ARGB:
            notes.append("Detectado: ARGB (5V, 3 pinos) — LEDs endereçáveis.")
        elif recommended == RgbProtocol.RGB:
            notes.append("Detectado: RGB (12V, 4 pinos) — LEDs analógicos.")
        elif devices:
            notes.append(
                "Protocolo não identificado com certeza. Confira o manual da ventoinha."
            )

        return ScanResult(
            platform=platform.system(),
            motherboard=motherboard,
            openrgb_available=openrgb_available,
            openrgb_error=openrgb_error,
            devices=devices,
            recommended_protocol=recommended,
            scan_notes=notes,
        )

    def _recommend_protocol(self, devices: list[DetectedDevice]) -> RgbProtocol | None:
        protocols = [device.protocol for device in devices if device.protocol != RgbProtocol.UNKNOWN]
        if not protocols:
            return None
        argb_count = protocols.count(RgbProtocol.ARGB)
        rgb_count = protocols.count(RgbProtocol.RGB)
        if argb_count >= rgb_count:
            return RgbProtocol.ARGB
        return RgbProtocol.RGB

    def _read_motherboard(self) -> MotherboardInfo:
        system = platform.system()
        if system == "Linux":
            return self._read_motherboard_linux()
        if system == "Windows":
            return self._read_motherboard_windows()
        return MotherboardInfo(None, None, None)

    def _read_motherboard_linux(self) -> MotherboardInfo:
        try:
            output = subprocess.check_output(
                ["dmidecode", "-t", "baseboard"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=5,
            )
        except (subprocess.SubprocessError, FileNotFoundError):
            return MotherboardInfo(None, None, None)

        manufacturer = self._parse_dmi_field(output, "Manufacturer")
        product = self._parse_dmi_field(output, "Product Name")
        version = self._parse_dmi_field(output, "Version")
        return MotherboardInfo(manufacturer, product, version)

    def _read_motherboard_windows(self) -> MotherboardInfo:
        try:
            output = subprocess.check_output(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer,Product,Version | ConvertTo-Json",
                ],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=10,
            )
        except (subprocess.SubprocessError, FileNotFoundError):
            return MotherboardInfo(None, None, None)

        import json

        try:
            data = json.loads(output)
            return MotherboardInfo(
                data.get("Manufacturer"),
                data.get("Product"),
                data.get("Version"),
            )
        except json.JSONDecodeError:
            return MotherboardInfo(None, None, None)

    @staticmethod
    def _parse_dmi_field(output: str, field_name: str) -> str | None:
        match = re.search(rf"^{field_name}:\s*(.+)$", output, re.MULTILINE)
        if not match:
            return None
        value = match.group(1).strip()
        return value or None
