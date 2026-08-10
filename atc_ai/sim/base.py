"""Modèle de données du vol et interface commune des connecteurs simulateur.

Chaque simulateur (MSFS 2024, X-Plane) expose une réalité différente : SimConnect
pour MSFS, UDP/datarefs pour X-Plane. On les ramène tous au même objet
``FlightState`` pour que le reste du programme (le cerveau ATC) n'ait jamais à
savoir quel simulateur tourne.
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class FlightPhase(str, Enum):
    """Phase de vol déduite de l'état de l'avion."""

    PARKED = "parked"
    TAXI = "taxi"
    TAKEOFF = "takeoff"
    CLIMB = "climb"
    CRUISE = "cruise"
    DESCENT = "descent"
    APPROACH = "approach"
    LANDING = "landing"
    UNKNOWN = "unknown"


@dataclass
class FlightState:
    """Instantané normalisé de l'avion, indépendant du simulateur.

    Les unités sont celles de l'aviation (pieds, nœuds, degrés) parce que c'est
    la langue dans laquelle l'ATC parle — pas de conversion mentale côté LLM.
    """

    # Identité
    callsign: str = "N/A"
    aircraft_type: str = "UNKN"

    # Position
    latitude: float = 0.0
    longitude: float = 0.0
    altitude_ft: float = 0.0          # altitude MSL
    altitude_agl_ft: float = 0.0      # hauteur sol
    heading_deg: float = 0.0          # cap magnétique

    # Dynamique
    ground_speed_kt: float = 0.0
    indicated_airspeed_kt: float = 0.0
    vertical_speed_fpm: float = 0.0
    on_ground: bool = True

    # Radio / transpondeur
    com1_mhz: float = 122.800
    transponder: str = "1200"

    # Renseigné par le simulateur quand il le peut
    nearest_airport: Optional[str] = None

    def phase(self) -> FlightPhase:
        """Déduit la phase de vol à partir de la cinématique.

        Heuristique volontairement simple : elle n'a pas besoin d'être parfaite,
        seulement de donner au contrôleur ATC un contexte crédible.
        """
        if self.on_ground:
            if self.ground_speed_kt < 1:
                return FlightPhase.PARKED
            if self.ground_speed_kt >= 45:
                return FlightPhase.TAKEOFF
            return FlightPhase.TAXI

        if self.vertical_speed_fpm > 300:
            if self.altitude_agl_ft < 1000:
                return FlightPhase.TAKEOFF
            return FlightPhase.CLIMB
        if self.vertical_speed_fpm < -300:
            if self.altitude_agl_ft < 3000:
                return FlightPhase.APPROACH
            return FlightPhase.DESCENT
        if self.altitude_agl_ft < 150:
            return FlightPhase.LANDING
        return FlightPhase.CRUISE

    def flight_level(self) -> str:
        """Renvoie l'altitude formatée façon ATC (FL350 ou '3 500 ft')."""
        if self.altitude_ft >= 18000:
            return f"FL{round(self.altitude_ft / 100):03d}"
        return f"{int(round(self.altitude_ft / 100.0) * 100)} ft"

    def summary(self) -> str:
        """Résumé compact injecté dans le prompt du contrôleur."""
        return (
            f"Indicatif: {self.callsign} ({self.aircraft_type}) | "
            f"Phase: {self.phase().value} | "
            f"Pos: {self.latitude:.4f},{self.longitude:.4f} | "
            f"Alt: {self.flight_level()} ({int(self.altitude_agl_ft)} ft sol) | "
            f"Cap: {int(self.heading_deg):03d}° | "
            f"Vitesse sol: {int(self.ground_speed_kt)} kt | "
            f"Vz: {int(self.vertical_speed_fpm):+d} ft/min | "
            f"COM1: {self.com1_mhz:.3f} | XPDR: {self.transponder} | "
            f"{'au sol' if self.on_ground else 'en vol'}"
        )


def haversine_nm(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distance en milles nautiques entre deux points géographiques."""
    r_nm = 3440.065
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return r_nm * 2 * math.asin(min(1.0, math.sqrt(a)))


class SimConnector(ABC):
    """Contrat commun à tous les connecteurs simulateur."""

    name: str = "abstract"

    @abstractmethod
    def connect(self) -> bool:
        """Tente d'établir le lien. Renvoie True si le simulateur répond."""

    @abstractmethod
    def is_connected(self) -> bool:
        """Indique si le lien est actif."""

    @abstractmethod
    def read_state(self) -> Optional[FlightState]:
        """Lit un instantané courant, ou None si indisponible."""

    def close(self) -> None:
        """Ferme proprement le lien (facultatif)."""
