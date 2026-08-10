"""ATC AI — contrôleur aérien virtuel piloté par IA pour MSFS 2024 et X-Plane.

Architecture en couches :
    sim/    lecture de l'état de l'avion (MSFS SimConnect, X-Plane UDP, démo)
    atc/    phraséologie + cerveau LLM (Claude) + contrôleur contextuel
    audio/  reconnaissance (STT) et synthèse (TTS) vocales, optionnelles
    ui/     interface graphique (Tkinter) ou ligne de commande
"""

__version__ = "0.1.0"
