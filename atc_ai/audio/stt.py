"""Reconnaissance vocale (Speech-To-Text) pour le « push-to-talk » pilote.

S'appuie sur ``SpeechRecognition`` + un moteur (Google Web Speech par défaut, ou
un modèle local si configuré). Optionnel : si la bibliothèque ou le micro sont
absents, ``available()`` renvoie False et l'interface bascule sur la saisie
texte.

    pip install SpeechRecognition pyaudio
"""

from __future__ import annotations

from typing import Optional

try:
    import speech_recognition as sr  # type: ignore

    _SR_AVAILABLE = True
except Exception:  # pragma: no cover
    sr = None  # type: ignore
    _SR_AVAILABLE = False


class SpeechToText:
    """Capture une transmission pilote au micro et la transcrit."""

    def __init__(self, language: str = "en-US", engine: str = "google",
                 enabled: bool = True) -> None:
        self.language = language
        self.engine = engine
        self._recognizer = None
        self._mic = None
        self._ready = False

        if enabled and _SR_AVAILABLE:
            try:
                self._recognizer = sr.Recognizer()
                self._mic = sr.Microphone()
                with self._mic as source:
                    self._recognizer.adjust_for_ambient_noise(source, duration=0.4)
                self._ready = True
            except Exception:  # pragma: no cover - pas de micro
                self._ready = False

    def available(self) -> bool:
        """True si la reconnaissance vocale est utilisable."""
        return self._ready

    def listen(self, timeout: float = 6.0, phrase_limit: float = 12.0) -> Optional[str]:
        """Écoute une phrase et renvoie sa transcription, ou None.

        Bloquant : à appeler dans un thread séparé côté interface.
        """
        if not self._ready or self._recognizer is None or self._mic is None:
            return None
        try:
            with self._mic as source:
                audio = self._recognizer.listen(
                    source, timeout=timeout, phrase_time_limit=phrase_limit
                )
            if self.engine == "google":
                return self._recognizer.recognize_google(audio, language=self.language)
            if self.engine == "sphinx":
                return self._recognizer.recognize_sphinx(audio, language=self.language)
            return self._recognizer.recognize_google(audio, language=self.language)
        except Exception:  # pragma: no cover - silence, bruit, réseau
            return None
