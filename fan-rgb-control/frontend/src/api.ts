export type RgbProtocol = 'argb' | 'rgb' | 'unknown'
export type ConnectionType = 'motherboard_header' | 'usb_hub' | 'proprietary' | 'unknown'

export interface DetectedDevice {
  id: string
  name: string
  protocol: RgbProtocol
  connection: ConnectionType
  zone_count: number
  led_count: number
  controllable: boolean
  source: string
  metadata: Record<string, string>
}

export interface ScanResponse {
  platform: string
  motherboard: {
    manufacturer: string | null
    product: string | null
    version: string | null
  }
  openrgb_available: boolean
  openrgb_error: string | null
  recommended_protocol: RgbProtocol | null
  scan_notes: string[]
  devices: DetectedDevice[]
}

const API_BASE = '/api'

export async function fetchScan(): Promise<ScanResponse> {
  const response = await fetch(`${API_BASE}/scan`)
  if (!response.ok) {
    throw new Error('Falha ao escanear hardware RGB')
  }
  return response.json()
}

export async function applyColor(
  deviceId: string,
  red: number,
  green: number,
  blue: number,
): Promise<void> {
  const response = await fetch(`${API_BASE}/color`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ device_id: deviceId, red, green, blue }),
  })

  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: 'Erro desconhecido' }))
    throw new Error(typeof payload.detail === 'string' ? payload.detail : 'Falha ao aplicar cor')
  }
}

export function protocolLabel(protocol: RgbProtocol | null): string {
  switch (protocol) {
    case 'argb':
      return 'ARGB (5V, 3 pinos)'
    case 'rgb':
      return 'RGB (12V, 4 pinos)'
    default:
      return 'Não identificado'
  }
}

export function connectionLabel(connection: ConnectionType): string {
  switch (connection) {
    case 'motherboard_header':
      return 'Header da placa-mãe'
    case 'usb_hub':
      return 'Hub USB'
    case 'proprietary':
      return 'Controladora proprietária'
    default:
      return 'Desconhecido'
  }
}

export function rgbToHex(red: number, green: number, blue: number): string {
  return `#${[red, green, blue].map((value) => value.toString(16).padStart(2, '0')).join('')}`
}

export function hexToRgb(hex: string): { red: number; green: number; blue: number } {
  const normalized = hex.replace('#', '')
  const value = Number.parseInt(normalized, 16)
  return {
    red: (value >> 16) & 255,
    green: (value >> 8) & 255,
    blue: value & 255,
  }
}
