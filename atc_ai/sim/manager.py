"""Sélection et détection automatique du simulateur actif.

L'utilisateur peut forcer un simulateur ('msfs', 'xplane', 'demo') ou laisser
'auto' : on essaie alors MSFS d'abord (SimConnect), puis X-Plane (UDP), et à
défaut on bascule sur le connecteur de démonstration.
"""

from __future__ import annotations

from typing import Optional

from .base import SimConnector
from .demo import DemoConnector
from .msfs import MSFSConnector, simconnect_available
from .xplane import XPlaneConnector


def create_connector(
    sim: str = "auto",
    callsign: str = "N/A",
    aircraft_type: str = "UNKN",
    xplane_host: str = "127.0.0.1",
) -> SimConnector:
    """Renvoie un connecteur connecté, en tentant la détection si sim='auto'.

    Ne lève jamais : en dernier recours, renvoie le connecteur de démonstration
    pour que le programme reste utilisable.
    """
    sim = sim.lower().strip()

    if sim == "msfs":
        c = MSFSConnector(callsign, aircraft_type)
        c.connect()
        return c
    if sim == "xplane":
        c = XPlaneConnector(callsign=callsign, aircraft_type=aircraft_type,
                            xplane_host=xplane_host)
        c.connect()
        return c
    if sim == "demo":
        c = DemoConnector(callsign, aircraft_type)
        c.connect()
        return c

    # Mode auto : on essaie chaque simulateur réel, puis on retombe sur la démo.
    if simconnect_available():
        msfs = MSFSConnector(callsign, aircraft_type)
        if msfs.connect():
            return msfs

    xp = XPlaneConnector(callsign=callsign, aircraft_type=aircraft_type,
                         xplane_host=xplane_host)
    if xp.connect():
        # On lit une fois pour vérifier que X-Plane pousse bien des données.
        import time
        time.sleep(0.5)
        if xp.read_state() is not None:
            return xp
        xp.close()

    demo = DemoConnector(callsign, aircraft_type)
    demo.connect()
    return demo
