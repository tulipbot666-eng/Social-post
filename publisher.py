"""
publishing/publisher.py — Publica vídeos em TikTok, Instagram e YouTube Shorts
"""
import logging
import os
from pathlib import Path

import config

logger = logging.getLogger(__name__)


# ─── YouTube ─────────────────────────────────────────────────────────────────

def publish_youtube(video_path: str, title: str, description: str, tags: list) -> bool:
    """Faz upload para o YouTube Shorts via Data API v3 com OAuth2."""
    try:
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload

        SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
        creds  = None

        # Tenta carregar credenciais salvas
        token_file = "youtube_token.json"
        if Path(token_file).exists():
            creds = Credentials.from_authorized_user_file(token_file, SCOPES)

        # Fluxo de autenticação se necessário
        if not creds or not creds.valid:
            flow  = InstalledAppFlow.from_client_secrets_file(
                config.YOUTUBE_CLIENT_SECRETS, SCOPES
            )
            creds = flow.run_local_server(port=0)
            with open(token_file, "w") as f:
                f.write(creds.to_json())

        youtube = build("youtube", "v3", credentials=creds)

        # Adiciona #Shorts ao título para garantir classificação como Short
        short_title = f"{title[:90]} #Shorts"

        body = {
            "snippet": {
                "title":       short_title,
                "description": description,
                "tags":        tags + ["shorts", "viral", "reaction"],
                "categoryId":  "24",
            },
            "status": {
                "privacyStatus": "public",
                "selfDeclaredMadeForKids": False,
            },
        }

        media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
        response = request.execute()

        video_id = response.get("id", "")
        logger.info(f"YouTube upload OK: https://youtube.com/shorts/{video_id}")
        return True

    except Exception as e:
        logger.error(f"Erro ao publicar no YouTube: {e}")
        return False


# ─── TikTok ──────────────────────────────────────────────────────────────────

def publish_tiktok(video_path: str, title: str, tags: list) -> bool:
    """
    Publica no TikTok via Content Posting API.
    Requer aprovação do TikTok Developer Portal (Content Posting API).
    """
    if not config.TIKTOK_CLIENT_KEY:
        logger.warning("Credenciais TikTok não configuradas. Pulando upload.")
        return False

    try:
        import requests

        # 1. Inicializa o upload (Direct Post)
        headers = {
            "Authorization": f"Bearer {config.TIKTOK_SESSION_ID}",
            "Content-Type":  "application/json; charset=UTF-8",
        }
        file_size = Path(video_path).stat().st_size

        init_body = {
            "post_info": {
                "title":           title[:150],
                "privacy_level":   "PUBLIC_TO_EVERYONE",
                "disable_duet":    False,
                "disable_comment": False,
                "disable_stitch":  False,
                "video_cover_timestamp_ms": 1000,
            },
            "source_info": {
                "source":          "FILE_UPLOAD",
                "video_size":      file_size,
                "chunk_size":      file_size,
                "total_chunk_count": 1,
            },
        }

        init_resp = requests.post(
            "https://open.tiktokapis.com/v2/post/publish/video/init/",
            headers=headers,
            json=init_body,
            timeout=30,
        )
        init_data = init_resp.json()

        if init_resp.status_code != 200:
            logger.error(f"TikTok init falhou: {init_data}")
            return False

        upload_url = init_data["data"]["upload_url"]
        publish_id = init_data["data"]["publish_id"]

        # 2. Envia o arquivo de vídeo
        with open(video_path, "rb") as f:
            upload_headers = {
                "Content-Range":  f"bytes 0-{file_size-1}/{file_size}",
                "Content-Length": str(file_size),
                "Content-Type":   "video/mp4",
            }
            upload_resp = requests.put(upload_url, data=f, headers=upload_headers, timeout=120)

        if upload_resp.status_code not in (200, 201):
            logger.error(f"TikTok upload falhou: {upload_resp.status_code}")
            return False

        logger.info(f"TikTok publicado! publish_id: {publish_id}")
        return True

    except Exception as e:
        logger.error(f"Erro ao publicar no TikTok: {e}")
        return False


# ─── Instagram ───────────────────────────────────────────────────────────────

def publish_instagram(video_path: str, caption: str) -> bool:
    """Publica Reel no Instagram via instagrapi."""
    if not config.INSTAGRAM_USERNAME:
        logger.warning("Credenciais Instagram não configuradas. Pulando.")
        return False

    try:
        from instagrapi import Client

        cl = Client()
        cl.login(config.INSTAGRAM_USERNAME, config.INSTAGRAM_PASSWORD)

        # Faz upload como Reel
        media = cl.clip_upload(
            path=video_path,
            caption=caption,
        )
        logger.info(f"Instagram Reel publicado: {media.pk}")
        cl.logout()
        return True

    except Exception as e:
        logger.error(f"Erro ao publicar no Instagram: {e}")
        return False


# ─── Dispatcher ──────────────────────────────────────────────────────────────

def publish_all(processed_video: dict) -> dict:
    """
    Publica o vídeo processado em todas as plataformas configuradas.

    Args:
        processed_video: dict com 'output_files', 'title', 'ai_reason', 'tags'

    Returns:
        dict com resultado de cada plataforma
    """
    output_files = processed_video.get("output_files", {})
    title        = processed_video.get("title", "Reação viral")[:100]
    reason       = processed_video.get("ai_reason", "")
    tags         = processed_video.get("tags", [])

    # Monta caption/descrição com créditos e hashtags
    caption = (
        f"{title}\n\n"
        f"#viral #reaction #reação #fyp #trending "
        f"{' '.join('#'+t for t in tags[:5] if t)}\n\n"
        f"📊 {reason}"
    )

    results = {}

    if "youtube" in output_files and config.PUBLISH_YOUTUBE:
        results["youtube"] = publish_youtube(
            output_files["youtube"], title, caption, tags
        )

    if "tiktok" in output_files and config.PUBLISH_TIKTOK:
        results["tiktok"] = publish_tiktok(
            output_files["tiktok"], caption, tags
        )

    if "instagram" in output_files and config.PUBLISH_INSTAGRAM:
        results["instagram"] = publish_instagram(
            output_files["instagram"], caption
        )

    published = [p for p, ok in results.items() if ok]
    failed    = [p for p, ok in results.items() if not ok]
    logger.info(f"Publicado em: {published} | Falhou: {failed}")
    return results
