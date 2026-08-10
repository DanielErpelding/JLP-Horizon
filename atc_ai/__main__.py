"""Point d'entrée : ``python -m atc_ai``.

Assemble les couches (simulateur, cerveau ATC, audio) puis lance l'interface
graphique par défaut, ou la ligne de commande si demandé / si Tkinter est absent.
"""

from __future__ import annotations

import argparse
import sys

from .atc.controller import ATCController
from .atc.llm import ATCBrain
from .audio.stt import SpeechToText
from .audio.tts import TextToSpeech
from .config import AppConfig
from .sim.manager import create_connector
from .ui.cli import run_cli


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="atc_ai",
        description="Contrôleur aérien virtuel IA pour MSFS 2024 et X-Plane.",
    )
    p.add_argument("--config", help="Chemin d'un fichier de configuration TOML.")
    p.add_argument("--sim", choices=["auto", "msfs", "xplane", "demo"],
                   help="Simulateur à utiliser (défaut : auto).")
    p.add_argument("--ui", choices=["gui", "cli"], help="Type d'interface.")
    p.add_argument("--callsign", help="Indicatif de l'avion (ex. FGKLM).")
    p.add_argument("--aircraft", help="Type d'avion (ex. A320).")
    p.add_argument("--model", help="Modèle Claude (défaut : claude-opus-5).")
    p.add_argument("--no-audio", action="store_true",
                   help="Désactive micro et voix.")
    return p.parse_args(argv)


def build_config(args: argparse.Namespace) -> AppConfig:
    cfg = AppConfig.load(args.config)
    if args.sim:
        cfg.sim = args.sim
    if args.ui:
        cfg.ui = args.ui
    if args.callsign:
        cfg.callsign = args.callsign
    if args.aircraft:
        cfg.aircraft_type = args.aircraft
    if args.model:
        cfg.model = args.model
    if args.no_audio:
        cfg.stt_enabled = False
        cfg.tts_enabled = False
    return cfg


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    cfg = build_config(args)

    connector = create_connector(
        sim=cfg.sim,
        callsign=cfg.callsign,
        aircraft_type=cfg.aircraft_type,
        xplane_host=cfg.xplane_host,
    )
    brain = ATCBrain(model=cfg.model, effort=cfg.effort)
    controller = ATCController(connector, brain)

    stt = SpeechToText(cfg.stt_language, cfg.stt_engine, enabled=cfg.stt_enabled)
    tts = TextToSpeech(cfg.tts_rate, voice=cfg.tts_voice, enabled=cfg.tts_enabled)

    if cfg.ui == "cli":
        run_cli(controller, tts)
        return 0

    # Interface graphique : import tardif pour tolérer l'absence de Tkinter.
    try:
        from .ui.app import ATCApp
    except Exception as exc:  # pragma: no cover - pas de Tkinter
        print(f"Interface graphique indisponible ({exc}). Passage en mode CLI.")
        run_cli(controller, tts)
        return 0

    ATCApp(controller, stt, tts).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
