"""Connecteur X-Plane via le protocole UDP natif (datarefs RREF).

X-Plane écoute des requêtes UDP sur 127.0.0.1:49000. On lui demande de nous
« pousser » périodiquement une liste de datarefs (RREF), puis on lit les valeurs
sur notre propre socket. Aucun plugin à installer côté X-Plane — il suffit
d'activer la réception réseau UDP (activée par défaut).

Docs du protocole : paquets "RREF\\0" (requête d'abonnement) et réponses "RREF"
contenant des paires (index, float32).
"""

from __future__ import annotations

import socket
import struct
import time
from typing import Dict, List, Optional, Tuple

from .base import FlightState, SimConnector

# (dataref, attribut FlightState, facteur d'échelle appliqué à la valeur brute)
_DATAREFS: List[Tuple[str, str, float]] = [
    ("sim/flightmodel/position/latitude", "latitude", 1.0),
    ("sim/flightmodel/position/longitude", "longitude", 1.0),
    ("sim/flightmodel/position/elevation", "altitude_ft", 3.28084),      # m -> ft
    ("sim/flightmodel/position/y_agl", "altitude_agl_ft", 3.28084),      # m -> ft
    ("sim/flightmodel/position/mag_psi", "heading_deg", 1.0),
    ("sim/flightmodel/position/groundspeed", "ground_speed_kt", 1.94384),  # m/s -> kt
    ("sim/flightmodel/position/indicated_airspeed", "indicated_airspeed_kt", 1.0),
    ("sim/flightmodel/position/vh_ind_fpm", "vertical_speed_fpm", 1.0),
    ("sim/flightmodel/failures/onground_any", "on_ground", 1.0),
    ("sim/cockpit/radios/com1_freq_hz", "com1_mhz", 0.01),               # x100 kHz -> MHz
    ("sim/cockpit/radios/transponder_code", "transponder", 1.0),
]


class XPlaneConnector(SimConnector):
    """Abonnement RREF à X-Plane, sans dépendance externe."""

    name = "X-Plane"

    def __init__(
        self,
        xplane_host: str = "127.0.0.1",
        xplane_port: int = 49000,
        listen_port: int = 49009,
        frequency_hz: int = 5,
        callsign: str = "N/A",
        aircraft_type: str = "UNKN",
    ) -> None:
        self.xplane_addr = (xplane_host, xplane_port)
        self.listen_port = listen_port
        self.frequency_hz = frequency_hz
        self._sock: Optional[socket.socket] = None
        self._connected = False
        self._last_rx = 0.0
        self._values: Dict[int, float] = {}
        self._state = FlightState(callsign=callsign, aircraft_type=aircraft_type)

    def connect(self) -> bool:
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self._sock.bind(("0.0.0.0", self.listen_port))
            self._sock.setblocking(False)
            self._subscribe()
            self._connected = True
            return True
        except OSError:
            self._connected = False
            return False

    def _subscribe(self) -> None:
        """Envoie une requête RREF par dataref, en s'en servant comme index."""
        assert self._sock is not None
        for idx, (dref, _attr, _scale) in enumerate(_DATAREFS):
            # Format : "RREF\0" + int freq + int index + 400s (nom du dataref)
            msg = struct.pack("<4sxii400s", b"RREF", self.frequency_hz, idx,
                              dref.encode("utf-8"))
            self._sock.sendto(msg, self.xplane_addr)

    def is_connected(self) -> bool:
        # On considère le lien vivant si des données sont arrivées récemment.
        return self._connected and (time.time() - self._last_rx) < 3.0

    def read_state(self) -> Optional[FlightState]:
        if self._sock is None:
            return None
        self._drain_socket()
        if not self._values:
            return None
        self._apply_values()
        return self._state

    def _drain_socket(self) -> None:
        """Vide tous les paquets UDP en attente sans bloquer."""
        assert self._sock is not None
        while True:
            try:
                data, _ = self._sock.recvfrom(2048)
            except (BlockingIOError, OSError):
                break
            if data[:4] != b"RREF":
                continue
            self._last_rx = time.time()
            # En-tête de 5 octets ("RREF\0"), puis des blocs de 8 octets.
            body = data[5:]
            for off in range(0, len(body) - 7, 8):
                idx, value = struct.unpack_from("<if", body, off)
                self._values[idx] = value

    def _apply_values(self) -> None:
        for idx, (_dref, attr, scale) in enumerate(_DATAREFS):
            if idx not in self._values:
                continue
            raw = self._values[idx] * scale
            if attr == "on_ground":
                self._state.on_ground = raw > 0.5
            elif attr == "transponder":
                self._state.transponder = f"{int(raw):04d}"
            else:
                setattr(self._state, attr, float(raw))

    def close(self) -> None:
        if self._sock is not None:
            try:
                # Fréquence 0 = désabonnement.
                for idx, (dref, _a, _s) in enumerate(_DATAREFS):
                    msg = struct.pack("<4sxii400s", b"RREF", 0, idx,
                                      dref.encode("utf-8"))
                    self._sock.sendto(msg, self.xplane_addr)
            except OSError:
                pass
            self._sock.close()
            self._sock = None
        self._connected = False
