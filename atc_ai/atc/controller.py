"""Cerveau ATC : orchestre état simulateur + LLM + phraséologie.

C'est le point d'entrée pour le reste du programme. On lui donne la transmission
du pilote (texte), il lit l'état courant du simulateur, choisit la facilité de
contrôle adéquate, interroge le LLM et renvoie la transmission du contrôleur.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ..sim.base import FlightState, SimConnector
from .llm import ATCBrain
from .phraseology import Facility, build_state_block, facility_for_phase


@dataclass
class Exchange:
    """Un échange radio complet, pour le journal et l'interface."""

    pilot: str
    controller: str
    facility: str


class ATCController:
    """Relie le simulateur au LLM pour produire un ATC contextuel."""

    def __init__(self, connector: SimConnector, brain: ATCBrain) -> None:
        self.connector = connector
        self.brain = brain
        self._last_state: Optional[FlightState] = None

    def current_state(self) -> Optional[FlightState]:
        """Lit et mémorise l'état courant de l'avion."""
        state = self.connector.read_state()
        if state is not None:
            self._last_state = state
        return self._last_state

    def current_facility(self) -> Facility:
        """Facilité de contrôle déduite de la phase de vol courante."""
        state = self._last_state or self.current_state()
        if state is None:
            return Facility.GROUND
        return facility_for_phase(state.phase(), state.on_ground)

    def handle_transmission(self, pilot_text: str) -> Exchange:
        """Traite une transmission pilote et renvoie la réponse du contrôleur."""
        state = self.current_state()
        facility = self.current_facility()
        if state is not None:
            state_block = build_state_block(state, facility)
        else:
            state_block = (
                "ÉTAT AVION : indisponible (simulateur non connecté).\n"
                f"Facilité active suggérée : {facility.value}\n"
            )
        controller_text = self.brain.respond(pilot_text, state_block)
        return Exchange(pilot=pilot_text, controller=controller_text,
                        facility=facility.value)

    def new_flight(self) -> None:
        """Réinitialise le contexte radio pour un nouveau vol."""
        self.brain.reset()
        self._last_state = None

    def close(self) -> None:
        self.connector.close()
