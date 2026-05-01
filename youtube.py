"""
discovery/youtube.py — Busca Shorts virais no YouTube
Usa a YouTube Data API v3 para buscar vídeos em trending e por hashtags.
"""
import logging
from googleapiclient.discovery import build
import config

logger = logging.getLogger(__name__)


def get_youtube_client():
    return build("youtube", "v3", developerKey=config.YOUTUBE_API_KEY)


def fetch_trending_shorts(max_results: int = 20, region_code: str = "BR") -> list[dict]:
    """
    Busca Shorts em alta no YouTube.
    Retorna lista de dicts com metadados do vídeo.
    """
    youtube = get_youtube_client()
    candidates = []

    try:
        # 1. Busca vídeos populares na categoria de entretenimento
        request = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            chart="mostPopular",
            regionCode=region_code,
            videoCategoryId="24",   # Entertainment
            maxResults=max_results,
        )
        response = request.execute()
        candidates.extend(_parse_youtube_videos(response.get("items", [])))

        # 2. Busca por hashtags de Shorts em alta
        for hashtag in ["#shorts", "#viral", "#trending"]:
            search_req = youtube.search().list(
                part="snippet",
                q=hashtag,
                type="video",
                videoDuration="short",     # menos de 4 min (pega Shorts)
                order="viewCount",
                regionCode=region_code,
                maxResults=10,
            )
            search_res = search_req.execute()
            video_ids = [item["id"]["videoId"] for item in search_res.get("items", [])]

            if video_ids:
                details_req = youtube.videos().list(
                    part="snippet,statistics,contentDetails",
                    id=",".join(video_ids),
                )
                details_res = details_req.execute()
                candidates.extend(_parse_youtube_videos(details_res.get("items", [])))

    except Exception as e:
        logger.error(f"Erro ao buscar YouTube Shorts: {e}")

    # Remove duplicatas por ID
    seen = set()
    unique = []
    for v in candidates:
        if v["id"] not in seen:
            seen.add(v["id"])
            unique.append(v)

    logger.info(f"YouTube: {len(unique)} vídeos encontrados")
    return unique


def _parse_youtube_videos(items: list) -> list[dict]:
    """Normaliza dados do YouTube para formato padrão do sistema."""
    result = []
    for item in items:
        snippet = item.get("snippet", {})
        stats   = item.get("statistics", {})
        result.append({
            "platform":     "youtube",
            "id":           item["id"],
            "url":          f"https://youtube.com/shorts/{item['id']}",
            "title":        snippet.get("title", ""),
            "description":  snippet.get("description", "")[:300],
            "channel":      snippet.get("channelTitle", ""),
            "views":        int(stats.get("viewCount", 0)),
            "likes":        int(stats.get("likeCount", 0)),
            "comments":     int(stats.get("commentCount", 0)),
            "published_at": snippet.get("publishedAt", ""),
            "thumbnail":    snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
            "tags":         snippet.get("tags", []),
        })
    return result
