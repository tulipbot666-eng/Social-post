"""
analysis/virality.py — Calcula score de viralidade com Claude IA
Combina métricas de engajamento com análise qualitativa do Claude.
"""
import json
import logging
import math
from datetime import datetime, timezone

import anthropic
import config

logger = logging.getLogger(__name__)
client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)


# ─── Score de engajamento baseado em métricas ───────────────────────────────

def _engagement_score(video: dict) -> float:
    """
    Score de 0-100 baseado em:
    - Taxa de likes / views (peso 40%)
    - Volume de views (peso 30%)
    - Taxa de comentários / views (peso 20%)
    - Velocidade de crescimento (peso 10%)
    """
    views    = max(video.get("views", 0), 1)
    likes    = video.get("likes", 0)
    comments = video.get("comments", 0)
    shares   = video.get("shares", 0)

    # Taxas de engajamento
    like_rate    = likes / views
    comment_rate = comments / views
    share_rate   = shares / views if shares else 0

    # Score de taxa de engajamento (0-40)
    engagement = min((like_rate * 100 + comment_rate * 200 + share_rate * 300), 1.0)
    engagement_score = engagement * 40

    # Score de volume (0-30) — escala logarítmica
    view_score = min(math.log10(max(views, 1)) / 8, 1.0) * 30

    # Score de comentários (0-20)
    comment_score = min(comment_rate * 500, 1.0) * 20

    # Score de velocidade (0-10) — aproximação com data de publicação
    velocity_score = 10  # padrão; pode ser refinado com dados históricos

    total = engagement_score + view_score + comment_score + velocity_score
    return round(min(total, 100), 2)


# ─── Análise qualitativa com Claude ─────────────────────────────────────────

def score_videos_with_ai(videos: list[dict]) -> list[dict]:
    """
    Envia lote de vídeos ao Claude para análise de potencial viral.
    Retorna os vídeos enriquecidos com 'virality_score' e 'ai_analysis'.
    """
    if not videos:
        return []

    # Pré-calcula score de engajamento para cada vídeo
    for v in videos:
        v["engagement_score"] = _engagement_score(v)

    # Prepara payload para o Claude
    videos_summary = []
    for i, v in enumerate(videos):
        videos_summary.append({
            "index":            i,
            "platform":         v["platform"],
            "title":            v["title"][:200],
            "views":            v["views"],
            "likes":            v["likes"],
            "comments":         v["comments"],
            "engagement_score": v["engagement_score"],
            "tags":             v.get("tags", [])[:5],
        })

    prompt = f"""
Você é um especialista em conteúdo viral para redes sociais (TikTok, Instagram, YouTube Shorts).

Analise os {len(videos_summary)} vídeos abaixo e avalie o potencial de cada um de CONTINUAR VIRALIZANDO se receber uma reação em picture-in-picture.

Para cada vídeo, retorne um JSON com:
- "index": índice do vídeo
- "virality_score": score de 0-100 (100 = máximo potencial viral)
- "reason": frase curta explicando por quê (máx. 80 chars)
- "best_for": plataforma mais indicada ("tiktok", "instagram", "youtube" ou "all")

Vídeos para analisar:
{json.dumps(videos_summary, ensure_ascii=False, indent=2)}

Responda APENAS com um array JSON válido, sem texto extra.
Exemplo: [{{"index":0,"virality_score":85,"reason":"Alta taxa de likes e tema trending","best_for":"all"}}]
"""

    try:
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = message.content[0].text.strip()
        # Remove possíveis marcadores de código
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        ai_results = json.loads(raw)

        # Combina score de engajamento (40%) com score do Claude (60%)
        ai_map = {r["index"]: r for r in ai_results}
        for i, v in enumerate(videos):
            ai = ai_map.get(i, {})
            ai_score   = ai.get("virality_score", 50)
            eng_score  = v["engagement_score"]
            final      = round(ai_score * 0.6 + eng_score * 0.4, 1)
            v["virality_score"] = final
            v["ai_reason"]      = ai.get("reason", "")
            v["best_for"]       = ai.get("best_for", "all")

    except Exception as e:
        logger.error(f"Erro na análise do Claude: {e}")
        # Fallback: usa só o score de engajamento
        for v in videos:
            v["virality_score"] = v["engagement_score"]
            v["ai_reason"]      = "Análise IA indisponível"
            v["best_for"]       = "all"

    # Ordena por score final (maior primeiro)
    videos.sort(key=lambda x: x["virality_score"], reverse=True)
    logger.info(f"Top 3 vídeos: {[(v['platform'], v['virality_score']) for v in videos[:3]]}")
    return videos


def filter_by_min_score(videos: list[dict], min_score: int = None) -> list[dict]:
    """Filtra vídeos abaixo do score mínimo configurado."""
    threshold = min_score or config.MIN_VIRALITY_SCORE
    filtered  = [v for v in videos if v.get("virality_score", 0) >= threshold]
    logger.info(f"{len(filtered)}/{len(videos)} vídeos passaram no filtro (score >= {threshold})")
    return filtered
