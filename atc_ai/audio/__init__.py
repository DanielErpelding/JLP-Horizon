"""Couche audio : reconnaissance et synthèse vocale (toutes deux optionnelles)."""

from .stt import SpeechToText
from .tts import TextToSpeech

__all__ = ["SpeechToText", "TextToSpeech"]
