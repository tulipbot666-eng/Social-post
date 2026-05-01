"""
main.py — Viral Reactor: Orquestrador Principal
Descobre vídeos virais → Analisa com IA → Adiciona reação PiP → Publica automaticamente

Uso:
    python main.py              # Roda uma vez agora
    python main.py --schedule   # Roda em loop a cada X horas (config em .env)
    python main.py --dry-run    # Só mostra os vídeos encontrados, não processa
"""
import argparse
import logging
import sys
import time
from datetime import datetime

import schedule

import config
from analysis.virality import filter_by_min_score, score_videos_with_ai
from discovery.instagram import fetch_trending_instagram
from discovery.tiktok import fetch_trending_tiktok
from discovery.youtube import fetch_trending_shorts
from processing.pip_overlay import process_video
from publishing.publisher import publish_all

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("viral_reactor.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("main")


# ─── Pipeline principal ───────────────────────────────────────────────────────

def run_pipeline(dry_run: bool = False):
    start = datetime.now()
    logger.info("=" * 60)
    logger.info(f"🚀 Viral Reactor iniciado — {start.strftime('%d/%m/%Y %H:%M')}")
    logger.info("=" * 60)

    # ── 1. DESCOBERTA ──────────────────────────────────────────────
    logger.info("📡 [1/4] Buscando vídeos virais nas plataformas...")
    all_videos = []

    youtube_videos  = fetch_trending_shorts(max_results=30)
    tiktok_videos   = fetch_trending_tiktok(max_results=30)
    instagram_videos= fetch_trending_instagram(max_results=20)

    all_videos = youtube_videos + tiktok_videos + instagram_videos
    logger.info(f"Total encontrado: {len(all_videos)} vídeos "
                f"(YT:{len(youtube_videos)} TT:{len(tiktok_videos)} IG:{len(instagram_videos)})")

    if not all_videos:
        logger.warning("Nenhum vídeo encontrado. Verifique as credenciais e APIs.")
        return

    # ── 2. ANÁLISE DE VIRALIDADE ───────────────────────────────────
    logger.info("🧠 [2/4] Analisando potencial viral com Claude IA...")
    scored_videos = score_videos_with_ai(all_videos)
    selected      = filter_by_min_score(scored_videos)[:config.MAX_VIDEOS_PER_RUN]

    if not selected:
        logger.warning(f"Nenhum vídeo com score >= {config.MIN_VIRALITY_SCORE}. Tente abaixar o mínimo.")
        return

    logger.info(f"\n{'─'*50}")
    logger.info("📊 TOP VÍDEOS SELECIONADOS:")
    for i, v in enumerate(selected, 1):
        logger.info(
            f"  {i}. [{v['platform'].upper()}] score={v['virality_score']:.1f} "
            f"| views={v['views']:,} | {v['title'][:60]}"
        )
        logger.info(f"     💡 {v.get('ai_reason', '')}")
    logger.info(f"{'─'*50}\n")

    if dry_run:
        logger.info("🔍 Modo dry-run ativado — parando aqui (sem download/publicação).")
        return

    # ── 3. PROCESSAMENTO (Download + PiP) ─────────────────────────
    logger.info("🎬 [3/4] Processando vídeos com overlay PiP...")
    processed = []
    for i, video in enumerate(selected, 1):
        logger.info(f"Processando {i}/{len(selected)}: {video['url']}")
        result = process_video(video)
        if result:
            processed.append(result)
        else:
            logger.warning(f"Falha ao processar: {video['url']}")

    if not processed:
        logger.error("Nenhum vídeo foi processado com sucesso.")
        return

    # ── 4. PUBLICAÇÃO ──────────────────────────────────────────────
    logger.info("📤 [4/4] Publicando nas plataformas...")
    total_published = 0
    for video in processed:
        pub_result = publish_all(video)
        if any(pub_result.values()):
            total_published += 1

    # ── RESUMO ─────────────────────────────────────────────────────
    elapsed = (datetime.now() - start).seconds
    logger.info("\n" + "=" * 60)
    logger.info(f"✅ Pipeline concluído em {elapsed}s")
    logger.info(f"   Selecionados: {len(selected)} | Processados: {len(processed)} | Publicados: {total_published}")
    logger.info("=" * 60 + "\n")


# ─── Entrypoint ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Viral Reactor — Sistema de reação automática")
    parser.add_argument("--schedule", action="store_true", help="Roda em loop automático")
    parser.add_argument("--dry-run",  action="store_true", help="Só descobre e pontua, sem processar")
    args = parser.parse_args()

    if not config.ANTHROPIC_API_KEY:
        logger.error("ANTHROPIC_API_KEY não configurada! Configure o .env primeiro.")
        sys.exit(1)

    if args.schedule:
        logger.info(f"⏰ Modo agendado: rodando a cada {config.SCHEDULE_HOURS}h")
        # Roda imediatamente na primeira vez
        run_pipeline(dry_run=args.dry_run)
        # Agenda execuções periódicas
        schedule.every(config.SCHEDULE_HOURS).hours.do(run_pipeline, dry_run=args.dry_run)
        while True:
            schedule.run_pending()
            time.sleep(60)
    else:
        run_pipeline(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
