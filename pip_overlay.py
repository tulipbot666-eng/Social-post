"""
processing/pip_overlay.py — Adiciona reação em Picture-in-Picture com FFmpeg
Compõe o vídeo de reação (webcam) sobre o vídeo viral.
"""
import logging
import os
import subprocess
import uuid
from pathlib import Path

import config

logger = logging.getLogger(__name__)

# Mapeamento de posição PiP → coordenadas FFmpeg
PIP_POSITIONS = {
    "TR": "W-w-{m}:{m}",             # Top-right
    "TL": "{m}:{m}",                  # Top-left
    "BR": "W-w-{m}:H-h-{m}",         # Bottom-right
    "BL": "{m}:H-h-{m}",             # Bottom-left
}


def download_video(url: str, platform: str) -> str | None:
    """
    Baixa o vídeo viral usando yt-dlp.
    Retorna o caminho local do arquivo baixado.
    """
    output_dir = Path(config.OUTPUT_DIR) / "downloads"
    output_dir.mkdir(parents=True, exist_ok=True)

    video_id  = str(uuid.uuid4())[:8]
    out_path  = str(output_dir / f"{platform}_{video_id}.mp4")

    cmd = [
        "yt-dlp",
        "--format", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]",
        "--merge-output-format", "mp4",
        "--output", out_path,
        "--no-playlist",
        "--quiet",
        url,
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode == 0 and Path(out_path).exists():
            logger.info(f"Download OK: {out_path}")
            return out_path
        else:
            logger.error(f"yt-dlp falhou: {result.stderr[:200]}")
            return None
    except subprocess.TimeoutExpired:
        logger.error("Download atingiu timeout (120s)")
        return None
    except FileNotFoundError:
        logger.error("yt-dlp não encontrado. Instale: pip install yt-dlp")
        return None


def add_pip_reaction(
    viral_video_path: str,
    reaction_video_path: str,
    output_path: str,
    platform: str = "tiktok",
) -> bool:
    """
    Compõe o vídeo de reação (PiP) sobre o vídeo viral usando FFmpeg.

    Layout:
    - Vídeo principal: viral_video (fundo, formato vertical 9:16)
    - Overlay PiP: reaction_video (canto superior direito por padrão)

    Args:
        viral_video_path:    Caminho do vídeo viral baixado
        reaction_video_path: Caminho do vídeo/webcam de reação
        output_path:         Caminho de saída do vídeo final
        platform:            Plataforma alvo (para definir resolução)

    Returns:
        True se sucesso, False se erro
    """
    fmt = config.VIDEO_FORMATS.get(platform, config.VIDEO_FORMATS["tiktok"])
    w, h = fmt["width"], fmt["height"]
    fps  = fmt["fps"]

    # Calcula dimensões do PiP
    pip_width  = int(w * config.PIP_SCALE)
    pip_height = int(pip_width * (9 / 16))   # mantém proporção 9:16 (rosto vertical)
    margin     = config.PIP_MARGIN

    # Posição do PiP
    position_template = PIP_POSITIONS.get(config.PIP_POSITION, PIP_POSITIONS["TR"])
    overlay_x = position_template.split(":")[0].replace("{m}", str(margin))
    overlay_y = position_template.split(":")[1].replace("{m}", str(margin))

    # Comando FFmpeg:
    # [0] = vídeo viral (fundo)
    # [1] = vídeo de reação (overlay PiP)
    # Filtros:
    #   - Escala e centraliza o vídeo viral em {w}x{h}
    #   - Escala o PiP para pip_width x pip_height com bordas arredondadas (via alphaextract)
    #   - Aplica overlay na posição definida
    #   - Limita duração ao vídeo mais curto (shortest)
    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-i", viral_video_path,
        "-i", reaction_video_path,
        "-filter_complex", (
            # Escala e padeia vídeo viral para formato vertical
            f"[0:v]scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,"
            f"fps={fps}[main];"

            # Escala o vídeo de reação + bordas arredondadas (máscara circular)
            f"[1:v]scale={pip_width}:{pip_height}:force_original_aspect_ratio=increase,"
            f"crop={pip_width}:{pip_height},"
            f"fps={fps}[pip_raw];"

            # Adiciona borda branca ao redor do PiP
            f"[pip_raw]pad={pip_width+6}:{pip_height+6}:3:3:white[pip_border];"

            # Overlay do PiP sobre o vídeo principal
            f"[main][pip_border]overlay={overlay_x}:{overlay_y}:shortest=1[out]"
        ),
        "-map", "[out]",
        "-map", "0:a?",              # Áudio do vídeo viral
        "-map", "1:a?",              # Áudio da reação (mix)
        "-filter:a", "amix=inputs=2:duration=shortest:weights=1 0.3",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",   # Otimiza para streaming
        "-t", str(fmt["max_duration"]),
        output_path,
    ]

    try:
        result = subprocess.run(
            ffmpeg_cmd, capture_output=True, text=True, timeout=300
        )
        if result.returncode == 0:
            size_mb = Path(output_path).stat().st_size / 1_048_576
            logger.info(f"PiP gerado: {output_path} ({size_mb:.1f} MB)")
            return True
        else:
            logger.error(f"FFmpeg erro:\n{result.stderr[-500:]}")
            return False
    except subprocess.TimeoutExpired:
        logger.error("FFmpeg atingiu timeout (300s)")
        return False
    except FileNotFoundError:
        logger.error("FFmpeg não encontrado. Instale: sudo apt install ffmpeg")
        return False


def process_video(video: dict) -> dict | None:
    """
    Pipeline completo para um vídeo:
    1. Baixa o vídeo viral
    2. Gera overlay PiP de reação
    3. Cria versões para cada plataforma

    Args:
        video: dict com metadados do vídeo (incluindo 'url' e 'platform')

    Returns:
        dict com caminhos dos vídeos processados por plataforma, ou None se falhar
    """
    output_dir = Path(config.OUTPUT_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)

    reaction_path = config.REACTION_VIDEO_PATH
    if not Path(reaction_path).exists():
        logger.error(f"Vídeo de reação não encontrado: {reaction_path}")
        return None

    # Download
    logger.info(f"Baixando [{video['platform']}]: {video['url']}")
    viral_path = download_video(video["url"], video["platform"])
    if not viral_path:
        return None

    results = {}
    video_id = video["id"]

    # Gera uma versão PiP para cada plataforma de destino
    platforms = [
        ("tiktok",    config.PUBLISH_TIKTOK),
        ("instagram", config.PUBLISH_INSTAGRAM),
        ("youtube",   config.PUBLISH_YOUTUBE),
    ]

    for platform, should_publish in platforms:
        if not should_publish:
            continue
        out_path = str(output_dir / f"{video_id}_{platform}_pip.mp4")
        logger.info(f"Gerando PiP para {platform}...")
        success = add_pip_reaction(viral_path, reaction_path, out_path, platform)
        if success:
            results[platform] = out_path

    # Remove vídeo viral bruto (economiza espaço)
    try:
        os.remove(viral_path)
    except Exception:
        pass

    if results:
        logger.info(f"Processado: {results}")
        return {**video, "output_files": results}
    return None
