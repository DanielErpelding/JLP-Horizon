"""Connecteur de démonstration : simule un vol sans aucun simulateur.

Permet de tester l'interface, la reconnaissance vocale et le contrôleur ATC
lorsqu'aucun simulateur n'est disponible (par exemple en développement). Le vol
suit un profil simple : mise en route, décollage, montée, croisière.
"""

from __future__ import annotations

import time
from typing import Optional

from .base import FlightState, SimConnector


class DemoConnector(SimConnector):
    """Génère un état de vol évolutif de façon déterministe."""

    name = "Démo"

    def __init__(self, callsign: str = "FGKLM", aircraft_type: str = "A320") -> None:
        self._t0 = time.time()
        self._state = FlightState(
            callsign=callsign,
            aircraft_type=aircraft_type,
            latitude=48.7233,   # Paris-Orly, seuil de piste
            longitude=2.3794,
            com1_mhz=118.700,
            transponder="2000",
            heading_deg=70.0,
        )

    def connect(self) -> bool:
        self._t0 = time.time()
        return True

    def is_connected(self) -> bool:
        return True

    def read_state(self) -> Optional[FlightState]:
        elapsed = time.time() - self._t0
        s = self._state
        if elapsed < 20:          # roulage
            s.on_ground = True
            s.ground_speed_kt = 12
            s.altitude_ft = 291
            s.altitude_agl_ft = 0
            s.vertical_speed_fpm = 0
        elif elapsed < 40:        # décollage
            s.on_ground = elapsed < 30
            s.ground_speed_kt = 60 + (elapsed - 20) * 6
            s.indicated_airspeed_kt = s.ground_speed_kt
            s.altitude_ft = 291 + max(0, (elapsed - 30)) * 200
            s.altitude_agl_ft = s.altitude_ft - 291
            s.vertical_speed_fpm = 2000 if elapsed >= 30 else 0
        else:                     # montée puis croisière
            s.on_ground = False
            s.ground_speed_kt = 280
            s.indicated_airspeed_kt = 280
            climb_secs = min(elapsed - 40, 300)
            s.altitude_ft = 2291 + climb_secs * 100
            s.altitude_agl_ft = s.altitude_ft - 291
            s.vertical_speed_fpm = 1800 if climb_secs < 300 else 0
        return s

    def close(self) -> None:
        pass
