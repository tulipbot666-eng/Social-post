"""
discovery/tiktok.py — Busca vídeos virais no TikTok
Usa a biblioteca TikTokApi (unofficial) com session_id do cookie.
"""
import logging
import asyncio
import config

logger = logging.getLogger(__name__)


async def _fetch_tiktok_async(max_results: int) -> list[dict]:
    try:
        from TikTokApi import TikTokApi
    except ImportError:
        logger.warning("TikTokApi não instalada. Rode: pip install TikTokApi")
        return []

    videos = []
    async with TikTokApi() as api:
        await api.create_sessions(
            ms_tokens=[config.TIKTOK_SESSION_ID],
            num_sessions=1,
            sleep_after=3,
        )
        # Busca vídeos em trending
        async for video in api.trending.videos(count=max_results):
            data = video.as_dict
            author = data.get("author", {})
            stats  = data.get("stats", {})
            videos.append({
                "platform":     "tiktok",
                "id":           data.get("id", ""),
                "url":          f"https://tiktok.com/@{author.get('uniqueId','')}/video/{data.get('id','')}",
                "title":        data.get("desc", ""),
                "description":  data.get("desc", ""),
                "channel":      author.get("uniqueId", ""),
                "views":        stats.get("playCount", 0),
                "likes":        stats.get("diggCount", 0),
                "comments":     stats.get("commentCount", 0),
                "shares":       stats.get("shareCount", 0),
                "published_at": str(data.get("createTime", "")),
                "thumbnail":    data.get("video", {}).get("cover", ""),
                "tags":         [t.get("hashtagName", "") for t in data.get("challenges", [])],
            })
    return videos


def fetch_trending_tiktok(max_results: int = 20) -> list[dict]:
    """Busca vídeos virais no TikTok."""
    if not config.TIKTOK_SESSION_ID:
        logger.warning("TIKTOK_SESSION_ID não configurado, pulando TikTok.")
        return []
    try:
        videos = asyncio.run(_fetch_tiktok_async(max_results))
        logger.info(f"TikTok: {len(videos)} vídeos encontrados")
        return videos
    except Exception as e:
        logger.error(f"Erro ao buscar TikTok: {e}")
        return []
