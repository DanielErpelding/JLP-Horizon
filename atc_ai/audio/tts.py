"""Synthèse vocale (Text-To-Speech) pour la voix du contrôleur.

S'appuie sur ``pyttsx3`` (hors ligne, multiplateforme). Optionnel : si absent,
``available()`` renvoie False et l'interface se contente d'afficher le texte.

    pip install pyttsx3
"""

from __future__ import annotations

try:
    import pyttsx3  # type: ignore

    _TTS_AVAILABLE = True
except Exception:  # pragma: no cover
    pyttsx3 = None  # type: ignore
    _TTS_AVAILABLE = False


class TextToSpeech:
    """Prononce les transmissions du contrôleur."""

    def __init__(self, rate: int = 175, volume: float = 1.0, voice: str = "",
                 enabled: bool = True) -> None:
        self._engine = None
        self._ready = False
        if enabled and _TTS_AVAILABLE:
            try:
                self._engine = pyttsx3.init()
                self._engine.setProperty("rate", rate)
                self._engine.setProperty("volume", volume)
                if voice:
                    self._select_voice(voice)
                self._ready = True
            except Exception:  # pragma: no cover
                self._ready = False

    def _select_voice(self, hint: str) -> None:
        assert self._engine is not None
        try:
            for v in self._engine.getProperty("voices"):
                if hint.lower() in (v.name or "").lower() or hint.lower() in (v.id or "").lower():
                    self._engine.setProperty("voice", v.id)
                    return
        except Exception:  # pragma: no cover
            pass

    def available(self) -> bool:
        """True si la synthèse vocale est utilisable."""
        return self._ready

    def say(self, text: str) -> None:
        """Prononce le texte (bloquant : à appeler dans un thread)."""
        if not self._ready or self._engine is None:
            return
        try:
            self._engine.say(text)
            self._engine.runAndWait()
        except Exception:  # pragma: no cover
            pass
