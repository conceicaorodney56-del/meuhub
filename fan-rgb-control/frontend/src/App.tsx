import { useCallback, useEffect, useState } from 'react'
import {
  applyColor,
  connectionLabel,
  fetchScan,
  hexToRgb,
  protocolLabel,
  rgbToHex,
  type DetectedDevice,
  type ScanResponse,
} from './api'

const PRESETS = [
  { name: 'Azul', red: 0, green: 120, blue: 255 },
  { name: 'Verde', red: 0, green: 255, blue: 80 },
  { name: 'Vermelho', red: 255, green: 40, blue: 40 },
  { name: 'Roxo', red: 160, green: 32, blue: 240 },
  { name: 'Branco', red: 255, green: 255, blue: 255 },
]

function App() {
  const [scan, setScan] = useState<ScanResponse | null>(null)
  const [selectedDeviceId, setSelectedDeviceId] = useState<string | null>(null)
  const [red, setRed] = useState(0)
  const [green, setGreen] = useState(120)
  const [blue, setBlue] = useState(255)
  const [loading, setLoading] = useState(true)
  const [applying, setApplying] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loadScan = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const result = await fetchScan()
      setScan(result)
      if (result.devices.length > 0) {
        setSelectedDeviceId((current) => current ?? result.devices[0].id)
      } else {
        setSelectedDeviceId(null)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao escanear')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadScan()
  }, [loadScan])

  const selectedDevice = scan?.devices.find((device) => device.id === selectedDeviceId) ?? null

  async function handleApplyColor() {
    if (!selectedDeviceId) {
      setError('Selecione um dispositivo RGB detectado.')
      return
    }

    setApplying(true)
    setError(null)
    setMessage(null)
    try {
      await applyColor(selectedDeviceId, red, green, blue)
      setMessage(`Cor aplicada em ${selectedDevice?.name ?? 'dispositivo'}.`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao aplicar cor')
    } finally {
      setApplying(false)
    }
  }

  function handleHexChange(hex: string) {
    const rgb = hexToRgb(hex)
    setRed(rgb.red)
    setGreen(rgb.green)
    setBlue(rgb.blue)
  }

  return (
    <main className="app">
      <header className="hero">
        <h1>Fan RGB Control</h1>
        <p>Detecta automaticamente ARGB ou RGB e controla ventoinhas sem controladora dedicada.</p>
      </header>

      <section className="panel">
        <h2>Detecção automática</h2>
        {loading && <p className="empty">Escaneando hardware...</p>}
        {!loading && scan && (
          <div className="grid">
            <div className="meta-row">
              <span className="badge info">SO: {scan.platform}</span>
              {scan.motherboard.product && (
                <span className="badge info">
                  Placa: {scan.motherboard.manufacturer} {scan.motherboard.product}
                </span>
              )}
              <span className={`badge ${scan.openrgb_available ? 'success' : 'warn'}`}>
                OpenRGB: {scan.openrgb_available ? 'conectado' : 'indisponível'}
              </span>
              <span className="badge info">
                Protocolo: {protocolLabel(scan.recommended_protocol)}
              </span>
            </div>

            {scan.openrgb_error && <p className="status error">{scan.openrgb_error}</p>}

            {scan.scan_notes.length > 0 && (
              <ul className="notes">
                {scan.scan_notes.map((note) => (
                  <li key={note}>{note}</li>
                ))}
              </ul>
            )}

            <div className="actions">
              <button type="button" className="secondary" onClick={() => void loadScan()}>
                Escanear novamente
              </button>
            </div>
          </div>
        )}
      </section>

      <div className="layout">
        <section className="panel">
          <h2>Dispositivos detectados</h2>
          {!loading && scan && scan.devices.length === 0 && (
            <p className="empty">
              Nenhum dispositivo encontrado. Conecte as ventoinhas em um header ARGB/RGB da placa-mãe
              e inicie o OpenRGB.
            </p>
          )}

          <div className="device-list">
            {scan?.devices.map((device) => (
              <DeviceCard
                key={device.id}
                device={device}
                selected={device.id === selectedDeviceId}
                onSelect={() => setSelectedDeviceId(device.id)}
              />
            ))}
          </div>
        </section>

        <section className="panel">
          <h2>Controle de cor</h2>
          <div className="color-controls">
            <div
              className="color-preview"
              style={{ backgroundColor: rgbToHex(red, green, blue) }}
            />

            <div className="color-picker-row">
              <input
                type="color"
                value={rgbToHex(red, green, blue)}
                onChange={(event) => handleHexChange(event.target.value)}
                aria-label="Seletor de cor"
              />
              <span>{rgbToHex(red, green, blue).toUpperCase()}</span>
            </div>

            <div className="color-inputs">
              <label>
                Vermelho
                <input
                  type="number"
                  min={0}
                  max={255}
                  value={red}
                  onChange={(event) => setRed(Number(event.target.value))}
                />
              </label>
              <label>
                Verde
                <input
                  type="number"
                  min={0}
                  max={255}
                  value={green}
                  onChange={(event) => setGreen(Number(event.target.value))}
                />
              </label>
              <label>
                Azul
                <input
                  type="number"
                  min={0}
                  max={255}
                  value={blue}
                  onChange={(event) => setBlue(Number(event.target.value))}
                />
              </label>
            </div>

            <div className="actions">
              {PRESETS.map((preset) => (
                <button
                  key={preset.name}
                  type="button"
                  className="secondary"
                  onClick={() => {
                    setRed(preset.red)
                    setGreen(preset.green)
                    setBlue(preset.blue)
                  }}
                >
                  {preset.name}
                </button>
              ))}
            </div>

            <button
              type="button"
              className="primary"
              disabled={!selectedDeviceId || applying}
              onClick={() => void handleApplyColor()}
            >
              {applying ? 'Aplicando...' : 'Aplicar cor'}
            </button>

            {message && <p className="status">{message}</p>}
            {error && <p className="status error">{error}</p>}
          </div>
        </section>
      </div>
    </main>
  )
}

function DeviceCard({
  device,
  selected,
  onSelect,
}: {
  device: DetectedDevice
  selected: boolean
  onSelect: () => void
}) {
  return (
    <article className={`device-card ${selected ? 'selected' : ''}`}>
      <h3>{device.name}</h3>
      <div className="meta-row">
        <span className="badge info">{protocolLabel(device.protocol)}</span>
        <span className="badge">{connectionLabel(device.connection)}</span>
        <span className="badge">{device.led_count} LEDs</span>
      </div>
      <button type="button" className="secondary" onClick={onSelect}>
        {selected ? 'Selecionado' : 'Selecionar'}
      </button>
    </article>
  )
}

export default App
