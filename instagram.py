"""
discovery/instagram.py — Busca Reels virais no Instagram
Usa instagrapi (unofficial) com login de usuário.
"""
import logging
import config

logger = logging.getLogger(__name__)


def fetch_trending_instagram(max_results: int = 20) -> list[dict]:
    """Busca Reels virais no Instagram via instagrapi."""
    if not config.INSTAGRAM_USERNAME or not config.INSTAGRAM_PASSWORD:
        logger.warning("Credenciais do Instagram não configuradas, pulando.")
        return []

    try:
        from instagrapi import Client
    except ImportError:
        logger.warning("instagrapi não instalada. Rode: pip install instagrapi")
        return []

    videos = []
    try:
        cl = Client()
        cl.login(config.INSTAGRAM_USERNAME, config.INSTAGRAM_PASSWORD)

        # Busca Reels por hashtags virais
        for tag in ["viral", "trending", "fyp", "reels"]:
            medias = cl.hashtag_medias_recent_v1(tag, amount=max_results // 4)
            for media in medias:
                if media.media_type != 2:   # 2 = vídeo/Reel
                    continue
                videos.append({
                    "platform":     "instagram",
                    "id":           str(media.pk),
                    "url":          f"https://instagram.com/p/{media.code}/",
                    "title":        (media.caption_text or "")[:200],
                    "description":  media.caption_text or "",
                    "channel":      media.user.username,
                    "views":        media.view_count or 0,
                    "likes":        media.like_count or 0,
                    "comments":     media.comment_count or 0,
                    "shares":       0,
                    "published_at": str(media.taken_at),
                    "thumbnail":    str(media.thumbnail_url or ""),
                    "tags":         [t.name for t in (media.usertags or [])],
                })

        cl.logout()
        logger.info(f"Instagram: {len(videos)} vídeos encontrados")

    except Exception as e:
        logger.error(f"Erro ao buscar Instagram: {e}")

    return videos
