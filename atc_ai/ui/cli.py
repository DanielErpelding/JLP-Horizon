"""Interface en ligne de commande (repli sans affichage graphique).

Utile quand Tkinter n'est pas disponible (serveur, session sans écran) ou pour
un usage purement clavier. Boucle simple : le pilote tape sa transmission, le
contrôleur répond (et la prononce si la synthèse vocale est disponible).
"""

from __future__ import annotations

from ..atc.controller import ATCController
from ..audio.tts import TextToSpeech


def run_cli(controller: ATCController, tts: TextToSpeech) -> None:
    print("=" * 60)
    print(f"  ATC AI — simulateur : {controller.connector.name}")
    print("  LLM :", "en ligne" if controller.brain.online else "hors ligne (règles)")
    print("  Tapez votre transmission, 'etat' pour l'état, 'quit' pour sortir.")
    print("=" * 60)
    try:
        while True:
            try:
                text = input("\nPILOTE ▸ ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not text:
                continue
            low = text.lower()
            if low in ("quit", "exit", "q"):
                break
            if low in ("etat", "state", "état"):
                state = controller.current_state()
                print(state.summary() if state else "  (simulateur non connecté)")
                continue
            exchange = controller.handle_transmission(text)
            print(f"ATC ({exchange.facility}) ▸ {exchange.controller}")
            if tts.available():
                tts.say(exchange.controller)
    finally:
        controller.close()
        print("\nFin de session.")
