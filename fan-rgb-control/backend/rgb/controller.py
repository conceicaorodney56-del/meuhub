from __future__ import annotations

from dataclasses import dataclass

from detector.openrgb_client import OpenRGBClient


@dataclass
class ColorRequest:
    device_id: str
    red: int
    green: int
    blue: int


class RgbController:
    def __init__(self) -> None:
        self._client = OpenRGBClient()

    def apply_color(self, request: ColorRequest) -> None:
        if not request.device_id.startswith("openrgb-"):
            raise ValueError(f"Dispositivo não suportado: {request.device_id}")

        device_index = int(request.device_id.removeprefix("openrgb-"))
        for channel in (request.red, request.green, request.blue):
            if not 0 <= channel <= 255:
                raise ValueError("Valores RGB devem estar entre 0 e 255.")

        self._client.set_static_color(
            device_index=device_index,
            red=request.red,
            green=request.green,
            blue=request.blue,
        )
