"""Connecteur Microsoft Flight Simulator 2024 via SimConnect.

Dépend de la bibliothèque ``SimConnect`` (paquet PyPI ``SimConnect``), qui n'est
disponible que sous Windows avec MSFS installé. L'import est protégé pour que le
reste du programme reste utilisable ailleurs (X-Plane, mode démo).

    pip install SimConnect
"""

from __future__ import annotations

from typing import Optional

from .base import FlightState, SimConnector

try:  # SimConnect n'existe que sous Windows + MSFS
    from SimConnect import SimConnect, AircraftRequests  # type: ignore

    _SIMCONNECT_AVAILABLE = True
except Exception:  # pragma: no cover - dépend de l'environnement
    SimConnect = None  # type: ignore
    AircraftRequests = None  # type: ignore
    _SIMCONNECT_AVAILABLE = False


def simconnect_available() -> bool:
    """True si la bibliothèque SimConnect a pu être importée."""
    return _SIMCONNECT_AVAILABLE


class MSFSConnector(SimConnector):
    """Lit l'état de l'avion depuis MSFS 2024 via SimConnect."""

    name = "MSFS 2024"

    def __init__(self, callsign: str = "N/A", aircraft_type: str = "UNKN") -> None:
        self._sm: Optional["SimConnect"] = None
        self._aq: Optional["AircraftRequests"] = None
        self._connected = False
        self._state = FlightState(callsign=callsign, aircraft_type=aircraft_type)

    def connect(self) -> bool:
        if not _SIMCONNECT_AVAILABLE:
            return False
        try:
            self._sm = SimConnect()
            # Cache de 200 ms : SimConnect met à jour en continu, inutile de
            # solliciter le simulateur à chaque lecture d'attribut.
            self._aq = AircraftRequests(self._sm, _time=200)
            self._connected = True
            return True
        except Exception:  # pragma: no cover - dépend de MSFS
            self._connected = False
            return False

    def is_connected(self) -> bool:
        return self._connected

    def _get(self, name: str, default: float = 0.0) -> float:
        assert self._aq is not None
        try:
            value = self._aq.get(name)
            return float(value) if value is not None else default
        except Exception:  # pragma: no cover
            return default

    def read_state(self) -> Optional[FlightState]:
        if not self._connected or self._aq is None:
            return None
        try:
            s = self._state
            # SimConnect donne lat/lon en degrés, altitudes en pieds, angles en
            # radians (heading), vitesses en pieds/s ou nœuds selon la variable.
            import math

            s.latitude = self._get("PLANE_LATITUDE")
            s.longitude = self._get("PLANE_LONGITUDE")
            s.altitude_ft = self._get("PLANE_ALTITUDE")
            s.altitude_agl_ft = self._get("PLANE_ALT_ABOVE_GROUND")
            s.heading_deg = math.degrees(self._get("PLANE_HEADING_DEGREES_MAGNETIC")) % 360
            s.ground_speed_kt = self._get("GROUND_VELOCITY")
            s.indicated_airspeed_kt = self._get("AIRSPEED_INDICATED")
            s.vertical_speed_fpm = self._get("VERTICAL_SPEED") * 60.0  # ft/s -> ft/min
            s.on_ground = self._get("SIM_ON_GROUND") > 0.5
            com1_hz = self._get("COM_ACTIVE_FREQUENCY:1")
            if com1_hz:
                s.com1_mhz = com1_hz  # déjà en MHz via SimConnect
            xpdr = self._get("TRANSPONDER_CODE:1")
            if xpdr:
                s.transponder = f"{int(xpdr):04d}"
            return s
        except Exception:  # pragma: no cover
            return None

    def close(self) -> None:
        if self._sm is not None:
            try:
                self._sm.exit()
            except Exception:  # pragma: no cover
                pass
        self._sm = None
        self._aq = None
        self._connected = False
