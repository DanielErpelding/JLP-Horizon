"""Couche simulateur : normalise MSFS 2024 et X-Plane en un ``FlightState``."""

from .base import FlightPhase, FlightState, SimConnector, haversine_nm
from .manager import create_connector

__all__ = [
    "FlightPhase",
    "FlightState",
    "SimConnector",
    "haversine_nm",
    "create_connector",
]
