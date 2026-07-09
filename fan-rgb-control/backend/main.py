from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from detector.hardware_scanner import HardwareScanner, RgbProtocol
from rgb.controller import ColorRequest, RgbController

app = FastAPI(
    title="Fan RGB Control",
    description="Controle de ventoinhas RGB com detecção automática ARGB/RGB",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

scanner = HardwareScanner()
controller = RgbController()


class ColorPayload(BaseModel):
    device_id: str
    red: int = Field(ge=0, le=255)
    green: int = Field(ge=0, le=255)
    blue: int = Field(ge=0, le=255)


def serialize_scan(result) -> dict[str, Any]:
    return {
        "platform": result.platform,
        "motherboard": {
            "manufacturer": result.motherboard.manufacturer,
            "product": result.motherboard.product,
            "version": result.motherboard.version,
        },
        "openrgb_available": result.openrgb_available,
        "openrgb_error": result.openrgb_error,
        "recommended_protocol": result.recommended_protocol.value if result.recommended_protocol else None,
        "scan_notes": result.scan_notes,
        "devices": [
            {
                "id": device.id,
                "name": device.name,
                "protocol": device.protocol.value,
                "connection": device.connection.value,
                "zone_count": device.zone_count,
                "led_count": device.led_count,
                "controllable": device.controllable,
                "source": device.source,
                "metadata": device.metadata,
            }
            for device in result.devices
        ],
    }


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/scan")
def scan_devices() -> dict[str, Any]:
    return serialize_scan(scanner.scan())


@app.get("/api/protocols")
def list_protocols() -> dict[str, list[dict[str, str]]]:
    return {
        "protocols": [
            {"id": RgbProtocol.ARGB.value, "label": "ARGB (5V, 3 pinos)", "description": "LEDs endereçáveis"},
            {"id": RgbProtocol.RGB.value, "label": "RGB (12V, 4 pinos)", "description": "LEDs analógicos"},
        ]
    }


@app.post("/api/color")
def set_color(payload: ColorPayload) -> dict[str, str]:
    try:
        controller.apply_color(
            ColorRequest(
                device_id=payload.device_id,
                red=payload.red,
                green=payload.green,
                blue=payload.blue,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=503,
            detail=(
                "Falha ao aplicar cor. Verifique se o OpenRGB está em execução "
                f"e se o dispositivo está acessível. Detalhe: {exc}"
            ),
        ) from exc

    return {"status": "applied", "device_id": payload.device_id}
