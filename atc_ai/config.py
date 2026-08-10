"""Configuration de l'application, chargeable depuis un fichier TOML.

Ordre de priorité : arguments en ligne de commande > fichier TOML > valeurs par
défaut. Le fichier est facultatif ; un exemple est fourni dans
``config.example.toml``.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any, Dict

try:  # tomllib fait partie de la stdlib depuis Python 3.11
    import tomllib  # type: ignore

    _TOML_AVAILABLE = True
except Exception:  # pragma: no cover
    tomllib = None  # type: ignore
    _TOML_AVAILABLE = False


@dataclass
class AppConfig:
    """Tous les réglages de l'application."""

    # Simulateur : 'auto' | 'msfs' | 'xplane' | 'demo'
    sim: str = "auto"
    xplane_host: str = "127.0.0.1"

    # Avion
    callsign: str = "FGKLM"
    aircraft_type: str = "A320"

    # LLM
    model: str = "claude-opus-5"
    effort: str = "low"

    # Audio
    stt_enabled: bool = True
    tts_enabled: bool = True
    stt_language: str = "en-US"
    stt_engine: str = "google"
    tts_rate: int = 175
    tts_voice: str = ""

    # Interface : 'gui' | 'cli'
    ui: str = "gui"

    @classmethod
    def load(cls, path: str | Path | None = None) -> "AppConfig":
        """Charge la configuration depuis un TOML, ou renvoie les valeurs par défaut."""
        cfg = cls()
        if path is None:
            return cfg
        p = Path(path)
        if not p.exists() or not _TOML_AVAILABLE:
            return cfg
        with p.open("rb") as f:
            data: Dict[str, Any] = tomllib.load(f)
        known = {f.name for f in fields(cls)}
        for key, value in data.items():
            if key in known:
                setattr(cfg, key, value)
        return cfg

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)
