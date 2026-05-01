# 🎬 Viral Reactor

Sistema automatizado que descobre vídeos virais no TikTok, Instagram e YouTube Shorts,
adiciona uma reação em **picture-in-picture (PiP)** e publica automaticamente nas três plataformas.

---

## 🗂️ Estrutura do projeto

```
viral_reactor/
├── main.py                  ← Orquestrador principal
├── config.py                ← Configurações centralizadas
├── .env.example             ← Template de variáveis (copie para .env)
├── requirements.txt
├── discovery/
│   ├── youtube.py           ← Busca Shorts virais (YouTube Data API)
│   ├── tiktok.py            ← Busca vídeos virais (TikTokApi unofficial)
│   └── instagram.py         ← Busca Reels virais (instagrapi)
├── analysis/
│   └── virality.py          ← Score de viralidade com Claude IA
├── processing/
│   └── pip_overlay.py       ← Download + overlay PiP com FFmpeg
└── publishing/
    └── publisher.py         ← Publica em YT, TikTok e Instagram
```

---

## ⚙️ Instalação

### 1. Dependências do sistema
```bash
# Ubuntu/Debian
sudo apt update && sudo apt install -y ffmpeg python3-pip

# macOS
brew install ffmpeg
```

### 2. Dependências Python
```bash
pip install -r requirements.txt

# Playwright (necessário para TikTokApi)
python -m playwright install
```

### 3. Configure as APIs

Copie `.env.example` para `.env` e preencha:

```bash
cp .env.example .env
nano .env
```

#### APIs necessárias:

| Serviço | Como conseguir |
|---------|----------------|
| **Anthropic (Claude)** | [console.anthropic.com](https://console.anthropic.com) |
| **YouTube Data API** | [console.cloud.google.com](https://console.cloud.google.com) → APIs → YouTube Data API v3 |
| **YouTube OAuth2** | Baixe `client_secret.json` do Google Console (tipo: Desktop App) |
| **TikTok session_id** | Logue no TikTok Web → F12 → Application → Cookies → `sessionid` |
| **Instagram** | Usuário e senha da sua conta |

### 4. Grave seu vídeo de reação

Grave um vídeo de você reagindo (pode deixar a tela escura, o sistema vai sobrepor).
Salve como `reaction.mp4` na raiz do projeto:

```bash
# Exemplo com ffmpeg (grava 60s da webcam)
ffmpeg -f v4l2 -i /dev/video0 -t 60 reaction.mp4

# macOS
ffmpeg -f avfoundation -i "0" -t 60 reaction.mp4
```

---

## 🚀 Uso

```bash
# Testar sem publicar (recomendado na primeira vez)
python main.py --dry-run

# Rodar uma vez
python main.py

# Modo automático (roda a cada X horas — configure SCHEDULE_HOURS no .env)
python main.py --schedule
```

---

## 📐 Como funciona o PiP

```
┌──────────────────────────────┐
│  Vídeo viral (fundo 9:16)   │ ← O vídeo baixado ocupa todo o frame
│                              │
│  ┌────────┐                  │
│  │  Seu   │  ← PiP 28%      │
│  │ rosto  │     top-right    │
│  └────────┘                  │
│                              │
│                              │
└──────────────────────────────┘
```

Configure a posição em `config.py`:
- `PIP_POSITION = "TR"` → Top-right (padrão)
- `PIP_POSITION = "BL"` → Bottom-left
- `PIP_SCALE = 0.28`    → 28% da largura do frame

---

## 🔧 Personalização

### Ajustar score mínimo de viralidade
```env
MIN_VIRALITY_SCORE=60   # Menos rigoroso (mais vídeos)
MIN_VIRALITY_SCORE=85   # Mais rigoroso (só os melhores)
```

### Publicar só em algumas plataformas
Em `config.py`:
```python
PUBLISH_TIKTOK    = True
PUBLISH_INSTAGRAM = False
PUBLISH_YOUTUBE   = True
```

---

## ⚠️ Avisos importantes

1. **Direitos autorais**: Sempre dê crédito ao criador original nas legendas. Verifique se o conteúdo permite reações antes de publicar.
2. **Rate limits**: Não rode com intervalos menores que 6h para evitar banimentos.
3. **TikTok Content Posting API**: Requer aprovação da TikTok. Enquanto não aprovado, use o upload manual.
4. **Instagram**: Use uma conta de negócios para maior estabilidade da API.

---

## 📊 Logs

O sistema gera `viral_reactor.log` com histórico completo de cada execução.
