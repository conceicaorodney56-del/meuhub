# Fan RGB Control

Software para controlar ventoinhas RGB **sem controladora dedicada**, com **detecção automática** de protocolo (ARGB vs RGB) e tipo de conexão.

Projeto separado do `meu-hub`.

## Como funciona

1. O backend escaneia o hardware via **OpenRGB** e identifica automaticamente:
   - **ARGB** (5V, 3 pinos) — LEDs endereçáveis
   - **RGB** (12V, 4 pinos) — LEDs analógicos
   - Tipo de conexão: header da placa-mãe, USB ou controladora proprietária
2. A interface web lista os dispositivos detectados e permite aplicar cores.

```text
Frontend (React)  →  Backend (FastAPI)  →  OpenRGB  →  Placa-mãe / ventoinhas
```

## Pré-requisitos

- **Windows** ou **Linux**
- Ventoinhas conectadas em header **ARGB** ou **RGB** da placa-mãe (não só na controladora do kit)
- [OpenRGB](https://openrgb.org) instalado, com **Server** ativo:
  - OpenRGB → Settings → Server → **Start Server** (porta padrão `6742`)
- Python 3.11+
- Node.js 20+

## Instalação rápida

```bash
chmod +x start.sh
./start.sh
```

Abra: http://127.0.0.1:5174

## Instalação manual

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8787
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## API

| Endpoint | Descrição |
|---|---|
| `GET /api/scan` | Escaneia hardware e detecta ARGB/RGB |
| `POST /api/color` | Aplica cor em um dispositivo |
| `GET /api/health` | Status do serviço |

Exemplo:

```bash
curl http://127.0.0.1:8787/api/scan
```

```bash
curl -X POST http://127.0.0.1:8787/api/color \
  -H "Content-Type: application/json" \
  -d '{"device_id":"openrgb-0","red":0,"green":120,"blue":255}'
```

## Detecção automática

O scanner analisa:

- Nome e metadados dos dispositivos OpenRGB
- Palavras-chave (`argb`, `5v`, `addressable`, `rgb`, `12v`, etc.)
- Fabricante da placa-mãe (`dmidecode` no Linux, WMI no Windows)

Se nada for detectado, verifique:

1. OpenRGB está aberto com Server ativo
2. Ventoinhas estão no header correto da placa-mãe
3. No Linux, regras udev do OpenRGB estão configuradas (ou rode com permissões adequadas)

## Limitações

- Depende do **OpenRGB** para falar com o hardware
- Ventoinhas presas a hubs proprietários (Corsair, NZXT, etc.) podem não funcionar sem o hub
- ARGB (5V) e RGB (12V) **não são intercambiáveis** — conectar errado danifica os LEDs

## Estrutura

```text
fan-rgb-control/
├── backend/
│   ├── detector/       # Detecção automática ARGB/RGB
│   ├── rgb/            # Aplicação de cores
│   └── main.py         # API FastAPI
├── frontend/           # Interface React
└── start.sh            # Sobe backend + frontend
```

## Próximos passos

- Perfis salvos (cores por jogo/app)
- Efeitos (respiração, arco-íris)
- Empacotamento desktop (Tauri/Electron)
- Modo offline com detecção SMBus direta
