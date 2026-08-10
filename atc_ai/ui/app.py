"""Interface graphique Tkinter du programme ATC AI.

Panneau de gauche : journal radio, saisie texte et bouton push-to-talk.
Panneau de droite : état de l'avion en temps réel et statut des composants.

Tkinter fait partie de la bibliothèque standard, donc aucune dépendance
supplémentaire pour l'interface. La reconnaissance et la synthèse vocale
s'exécutent dans des threads pour ne jamais bloquer la boucle d'événements.
"""

from __future__ import annotations

import threading

import tkinter as tk
from tkinter import scrolledtext, ttk

from ..atc.controller import ATCController
from ..audio.stt import SpeechToText
from ..audio.tts import TextToSpeech

_BG = "#0B0F14"
_PANEL = "#141B22"
_ACCENT = "#7DD3C0"
_TEXT = "#D7E0EA"
_MUTED = "#7A8898"
_PILOT = "#E0A458"
_MONO = ("JetBrains Mono", "Consolas", "monospace")


class ATCApp:
    """Fenêtre principale reliant contrôleur, micro et haut-parleur."""

    def __init__(
        self,
        controller: ATCController,
        stt: SpeechToText,
        tts: TextToSpeech,
    ) -> None:
        self.controller = controller
        self.stt = stt
        self.tts = tts
        self._listening = False

        self.root = tk.Tk()
        self.root.title("ATC AI — MSFS 2024 / X-Plane")
        self.root.configure(bg=_BG)
        self.root.geometry("980x600")

        self._build_ui()
        self._refresh_state()  # démarre la boucle de rafraîchissement

    # ---- Construction de l'interface -----------------------------------
    def _build_ui(self) -> None:
        header = tk.Frame(self.root, bg=_BG)
        header.pack(fill="x", padx=16, pady=(12, 4))
        tk.Label(
            header, text="● ATC AI", fg=_ACCENT, bg=_BG,
            font=(_MONO[0], 13, "bold"),
        ).pack(side="left")
        self.sim_label = tk.Label(
            header, text=f"Sim : {self.controller.connector.name}",
            fg=_MUTED, bg=_BG, font=(_MONO[0], 10),
        )
        self.sim_label.pack(side="right")

        body = tk.Frame(self.root, bg=_BG)
        body.pack(fill="both", expand=True, padx=16, pady=8)

        # Colonne gauche : journal radio + saisie
        left = tk.Frame(body, bg=_PANEL)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        self.log = scrolledtext.ScrolledText(
            left, bg=_PANEL, fg=_TEXT, font=(_MONO[0], 11),
            insertbackground=_TEXT, relief="flat", wrap="word", padx=10, pady=10,
        )
        self.log.pack(fill="both", expand=True)
        self.log.tag_config("pilot", foreground=_PILOT)
        self.log.tag_config("atc", foreground=_ACCENT)
        self.log.tag_config("sys", foreground=_MUTED, font=(_MONO[0], 9))
        self.log.configure(state="disabled")

        entry_row = tk.Frame(left, bg=_PANEL)
        entry_row.pack(fill="x", padx=8, pady=8)
        self.entry = tk.Entry(
            entry_row, bg=_BG, fg=_TEXT, insertbackground=_TEXT,
            relief="flat", font=(_MONO[0], 11),
        )
        self.entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        self.entry.bind("<Return>", lambda _e: self._send_text())

        tk.Button(
            entry_row, text="Transmettre", command=self._send_text,
            bg=_ACCENT, fg=_BG, relief="flat", font=(_MONO[0], 10, "bold"),
            activebackground=_ACCENT, padx=12,
        ).pack(side="left")

        self.ptt = tk.Button(
            entry_row, text="🎙 Parler", command=self._push_to_talk,
            bg=_PANEL, fg=_TEXT, relief="flat", font=(_MONO[0], 10),
            highlightbackground=_MUTED, padx=12,
        )
        self.ptt.pack(side="left", padx=(8, 0))
        if not self.stt.available():
            self.ptt.configure(state="disabled", text="🎙 (micro absent)")

        # Colonne droite : état de l'avion
        right = tk.Frame(body, bg=_PANEL, width=280)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        tk.Label(
            right, text="ÉTAT AVION", fg=_MUTED, bg=_PANEL,
            font=(_MONO[0], 10, "bold"),
        ).pack(anchor="w", padx=12, pady=(12, 6))
        self.state_text = tk.Label(
            right, text="…", fg=_TEXT, bg=_PANEL, justify="left",
            font=(_MONO[0], 10), anchor="nw",
        )
        self.state_text.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        self._log_system(self._startup_status())

    def _startup_status(self) -> str:
        parts = [f"Simulateur : {self.controller.connector.name}"]
        parts.append("LLM : " + ("Claude en ligne" if self.controller.brain.online
                                  else "hors ligne (règles de secours)"))
        parts.append("Micro : " + ("prêt" if self.stt.available() else "indisponible"))
        parts.append("Voix : " + ("prête" if self.tts.available() else "indisponible"))
        return " | ".join(parts)

    # ---- Journal --------------------------------------------------------
    def _log_line(self, prefix: str, text: str, tag: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", f"{prefix} ", tag)
        self.log.insert("end", text + "\n", tag)
        self.log.see("end")
        self.log.configure(state="disabled")

    def _log_system(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", f"— {text}\n", "sys")
        self.log.see("end")
        self.log.configure(state="disabled")

    # ---- Envoi d'une transmission --------------------------------------
    def _send_text(self) -> None:
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self._transmit(text)

    def _push_to_talk(self) -> None:
        if self._listening or not self.stt.available():
            return
        self._listening = True
        self.ptt.configure(text="🎙 Écoute…", state="disabled")
        threading.Thread(target=self._listen_worker, daemon=True).start()

    def _listen_worker(self) -> None:
        text = self.stt.listen()
        self.root.after(0, self._listen_done, text)

    def _listen_done(self, text: str | None) -> None:
        self._listening = False
        self.ptt.configure(text="🎙 Parler", state="normal")
        if text:
            self._transmit(text)
        else:
            self._log_system("Aucune transmission détectée.")

    def _transmit(self, pilot_text: str) -> None:
        self._log_line("PILOTE ▸", pilot_text, "pilot")
        threading.Thread(target=self._atc_worker, args=(pilot_text,),
                         daemon=True).start()

    def _atc_worker(self, pilot_text: str) -> None:
        exchange = self.controller.handle_transmission(pilot_text)
        self.root.after(0, self._atc_done, exchange)

    def _atc_done(self, exchange) -> None:  # type: ignore[no-untyped-def]
        self._log_line(f"ATC ({exchange.facility}) ▸", exchange.controller, "atc")
        if self.tts.available():
            threading.Thread(target=self.tts.say, args=(exchange.controller,),
                             daemon=True).start()

    # ---- Boucle de rafraîchissement de l'état --------------------------
    def _refresh_state(self) -> None:
        state = self.controller.current_state()
        if state is not None:
            lines = [
                f"Indicatif : {state.callsign}",
                f"Type      : {state.aircraft_type}",
                f"Phase     : {state.phase().value}",
                f"Facilité  : {self.controller.current_facility().value}",
                "",
                f"Altitude  : {state.flight_level()}",
                f"Sol (AGL) : {int(state.altitude_agl_ft)} ft",
                f"Cap       : {int(state.heading_deg):03d}°",
                f"Vit. sol  : {int(state.ground_speed_kt)} kt",
                f"Vz        : {int(state.vertical_speed_fpm):+d} ft/min",
                "",
                f"Position  : {state.latitude:.4f}, {state.longitude:.4f}",
                f"COM1      : {state.com1_mhz:.3f} MHz",
                f"XPDR      : {state.transponder}",
                f"État      : {'au sol' if state.on_ground else 'en vol'}",
            ]
            self.state_text.configure(text="\n".join(lines))
        else:
            self.state_text.configure(text="Simulateur non connecté.")
        self.root.after(1000, self._refresh_state)

    def run(self) -> None:
        try:
            self.root.mainloop()
        finally:
            self.controller.close()
