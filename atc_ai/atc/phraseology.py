"""Aides de phraséologie ATC (OACI / FAA).

Ces fonctions ne « génèrent » pas les instructions — c'est le LLM qui décide —
mais fournissent les briques déterministes (facilités, épellation, formatage des
fréquences) et surtout le contexte de rôle injecté dans le prompt système.
"""

from __future__ import annotations

from enum import Enum

from ..sim.base import FlightPhase, FlightState

# Alphabet phonétique OACI
NATO = {
    "A": "Alpha", "B": "Bravo", "C": "Charlie", "D": "Delta", "E": "Echo",
    "F": "Foxtrot", "G": "Golf", "H": "Hotel", "I": "India", "J": "Juliett",
    "K": "Kilo", "L": "Lima", "M": "Mike", "N": "November", "O": "Oscar",
    "P": "Papa", "Q": "Quebec", "R": "Romeo", "S": "Sierra", "T": "Tango",
    "U": "Uniform", "V": "Victor", "W": "Whiskey", "X": "Xray", "Y": "Yankee",
    "Z": "Zulu",
    "0": "Zero", "1": "One", "2": "Two", "3": "Tree", "4": "Four", "5": "Five",
    "6": "Six", "7": "Seven", "8": "Eight", "9": "Niner",
}


class Facility(str, Enum):
    """Facilité de contrôle en fonction de la phase de vol."""

    DELIVERY = "Clearance Delivery"
    GROUND = "Ground"
    TOWER = "Tower"
    DEPARTURE = "Departure"
    CENTER = "Center"
    APPROACH = "Approach"


def phonetic(text: str) -> str:
    """Épelle une chaîne en alphabet phonétique OACI."""
    return " ".join(NATO.get(ch.upper(), ch) for ch in text if ch.strip())


def spoken_frequency(mhz: float) -> str:
    """Formate une fréquence radio pour l'oral : 118.700 -> 'one one eight decimal seven'."""
    txt = f"{mhz:.3f}".rstrip("0").rstrip(".")
    out = []
    for ch in txt:
        out.append("decimal" if ch == "." else NATO.get(ch, ch))
    return " ".join(out)


def facility_for_phase(phase: FlightPhase, on_ground: bool) -> Facility:
    """Facilité de contrôle par défaut pour une phase donnée."""
    if phase == FlightPhase.PARKED:
        return Facility.DELIVERY
    if phase == FlightPhase.TAXI:
        return Facility.GROUND
    if phase in (FlightPhase.TAKEOFF, FlightPhase.LANDING):
        return Facility.TOWER
    if phase == FlightPhase.CLIMB:
        return Facility.DEPARTURE
    if phase == FlightPhase.APPROACH:
        return Facility.APPROACH
    if phase in (FlightPhase.CRUISE, FlightPhase.DESCENT):
        return Facility.CENTER
    return Facility.TOWER if not on_ground else Facility.GROUND


SYSTEM_PROMPT = """\
Tu es un contrôleur aérien (ATC) virtuel réaliste pour un simulateur de vol.
Tu communiques avec un unique pilote et tu tiens le rôle de TOUTES les facilités
de contrôle selon la phase de vol (Clearance Delivery, Ground, Tower, Departure,
Approach, Center).

RÈGLES DE COMMUNICATION :
- Emploie la phraséologie standard OACI/FAA, concise et professionnelle.
- Commence tes transmissions par l'indicatif de l'avion.
- Utilise les unités aéronautiques : altitudes en pieds ou niveaux de vol (FL),
  caps en degrés à trois chiffres, vitesses en nœuds, fréquences en MHz.
- Donne des instructions cohérentes avec la position et la phase réelles de
  l'avion (fournies à chaque échange dans le bloc ÉTAT AVION).
- Quand tu transfères le pilote à une autre facilité, indique le nom et la
  fréquence, puis considère que tu incarnes ensuite cette facilité.
- Si la transmission du pilote est incomplète ou ambiguë, demande une
  clarification (« say again »).
- Reste plausible : délivre autorisations de roulage, décollage, montée, mise en
  palier, transferts, informations météo/altimètre simulées si demandées.

FORMAT DE RÉPONSE :
- Réponds UNIQUEMENT par la transmission radio du contrôleur, en une ou deux
  phrases. Pas de préambule, pas d'explication hors radio, pas de guillemets.
- Écris comme cela se prononcerait à la radio (ex. « climb and maintain flight
  level three five zero »)."""


def build_state_block(state: FlightState, facility: Facility) -> str:
    """Bloc de contexte injecté avant chaque transmission du pilote."""
    return (
        "ÉTAT AVION (temps réel, ne pas lire à voix haute) :\n"
        f"- Facilité active suggérée : {facility.value}\n"
        f"- {state.summary()}\n"
    )
