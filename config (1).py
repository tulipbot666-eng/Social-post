"""
config.py — Centraliza todas as configurações do Viral Reactor
"""
import os

# No Render, variáveis vêm do dashboard — não precisa de .env
# Localmente, pode usar python-dotenv se quiser:
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# --- APIs ---
ANTHROPIC_API_KEY       = os.environ.get("ANTHROPIC_API_KEY", "")
YOUTUBE_API_KEY         = os.environ.get("YOUTUBE_API_KEY", "")
YOUTUBE_CLIENT_SECRETS  = os.environ.get("YOUTUBE_CLIENT_SECRETS_FILE", "client_secret.json")
TIKTOK_SESSION_ID       = os.environ.get("TIKTOK_SESSION_ID", "")
TIKTOK_CLIENT_KEY       = os.environ.get("TIKTOK_CLIENT_KEY", "")
TIKTOK_CLIENT_SECRET    = os.environ.get("TIKTOK_CLIENT_SECRET", "")
INSTAGRAM_USERNAME      = os.environ.get("INSTAGRAM_USERNAME", "")
INSTAGRAM_PASSWORD      = os.environ.get("INSTAGRAM_PASSWORD", "")

# --- Processamento ---
# No Render use /tmp (única pasta com permissão de escrita)
REACTION_VIDEO_PATH     = os.environ.get("REACTION_VIDEO_PATH", "reaction.mp4")
OUTPUT_DIR              = os.environ.get("OUTPUT_DIR", "/tmp/output_videos")
MAX_VIDEOS_PER_RUN      = int(os.environ.get("MAX_VIDEOS_PER_RUN", "3"))
MIN_VIRALITY_SCORE      = int(os.environ.get("MIN_VIRALITY_SCORE", "70"))
SCHEDULE_HOURS          = int(os.environ.get("SCHEDULE_HOURS", "6"))

# --- PiP Layout ---
# Posição e tamanho da janela de reação (em % do vídeo original)
PIP_SCALE    = 0.28   # 28% da largura do vídeo principal
PIP_POSITION = "TR"   # TR=top-right, TL=top-left, BR=bottom-right, BL=bottom-left
PIP_MARGIN   = 20     # pixels de margem

# --- Plataformas ---
PUBLISH_TIKTOK    = True
PUBLISH_INSTAGRAM = True
PUBLISH_YOUTUBE   = True

# --- Formatos de vídeo por plataforma ---
VIDEO_FORMATS = {
    "tiktok":    {"width": 1080, "height": 1920, "fps": 30, "max_duration": 60},
    "instagram": {"width": 1080, "height": 1920, "fps": 30, "max_duration": 90},
    "youtube":   {"width": 1080, "height": 1920, "fps": 60, "max_duration": 60},
}
