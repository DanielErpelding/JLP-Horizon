# ATC AI — Contrôleur aérien virtuel pour MSFS 2024 & X-Plane

Application de bureau Python qui joue le rôle d'un **contrôleur aérien (ATC)**
piloté par IA. Elle lit en temps réel la position et la phase de vol de votre
avion dans le simulateur, écoute vos transmissions au micro, et vous répond avec
une voix synthétique en phraséologie ATC standard — le tout généré par le modèle
Claude d'Anthropic en fonction de la situation réelle de votre vol.

## Fonctionnalités

- **Deux simulateurs** : MSFS 2024 (via SimConnect) et X-Plane (via UDP natif,
  sans plugin). Détection automatique du simulateur actif.
- **ATC contextuel** : les instructions tiennent compte de la position, de
  l'altitude, du cap, de la vitesse et de la phase de vol réelles (roulage,
  décollage, montée, croisière, approche…).
- **Push-to-talk** : parlez au micro, la transmission est transcrite (STT).
- **Voix du contrôleur** : réponses lues à voix haute (TTS).
- **Interface graphique** (Tkinter) ou **ligne de commande**.
- **Dégradation gracieuse** : fonctionne même sans clé API (règles de secours),
  sans micro (saisie clavier), sans simulateur (mode démo).

## Architecture

```
atc_ai/
├── sim/          Lecture de l'état de l'avion → objet FlightState normalisé
│   ├── base.py       FlightState + interface SimConnector + phases de vol
│   ├── msfs.py       MSFS 2024 via SimConnect (Windows)
│   ├── xplane.py     X-Plane via datarefs UDP (RREF)
│   ├── demo.py       Vol simulé (pas de simulateur requis)
│   └── manager.py    Détection automatique / sélection
├── atc/          Cerveau ATC
│   ├── phraseology.py  Phraséologie OACI/FAA, facilités, prompt système
│   ├── llm.py          Client Claude (Opus 5) + moteur de secours
│   └── controller.py   Orchestration état + LLM
├── audio/        Vocal (optionnel)
│   ├── stt.py        Reconnaissance vocale (SpeechRecognition)
│   └── tts.py        Synthèse vocale (pyttsx3)
├── ui/           Interface graphique (Tkinter) et CLI
├── config.py     Configuration (TOML)
└── __main__.py   Point d'entrée
```

## Installation

```bash
pip install -r requirements.txt        # tout est optionnel — voir le fichier
export ANTHROPIC_API_KEY=sk-ant-...     # ou : ant auth login
```

- **MSFS 2024** : `pip install SimConnect` (Windows). Lancez MSFS avant l'app.
- **X-Plane** : rien à installer. Vérifiez que la réception UDP est active
  (Réglages → Réseau, activée par défaut). L'app s'abonne aux datarefs.
- **Micro** : nécessite `SpeechRecognition` + `pyaudio` (voir requirements.txt).

## Utilisation

```bash
python -m atc_ai                        # détection auto + interface graphique
python -m atc_ai --sim xplane           # forcer X-Plane
python -m atc_ai --sim msfs             # forcer MSFS 2024
python -m atc_ai --sim demo --ui cli    # démo, sans simulateur, en console
python -m atc_ai --no-audio             # sans micro ni voix (clavier + texte)
python -m atc_ai --config config.toml   # charger une configuration
```

### Options principales

| Option | Description |
|--------|-------------|
| `--sim` | `auto` \| `msfs` \| `xplane` \| `demo` |
| `--ui` | `gui` (Tkinter) \| `cli` |
| `--callsign` | Indicatif de l'avion (ex. `FGKLM`) |
| `--aircraft` | Type d'avion (ex. `A320`) |
| `--model` | Modèle Claude (défaut `claude-opus-5`) |
| `--no-audio` | Désactive micro et voix |

## Exemple d'échange

```
PILOTE ▸ Orly ground, F-GKLM, request taxi
ATC (Ground) ▸ F-GKLM, taxi to holding point runway two five via taxiway Alpha.
PILOTE ▸ Ready for departure
ATC (Tower) ▸ F-GKLM, wind two four zero at eight, runway two five, cleared for takeoff.
```

## Notes techniques

- Le modèle par défaut est **Claude Opus 5** avec pensée adaptative et effort
  `low` pour des réponses radio rapides. Ajustez `effort`/`model` dans la config.
- Sans clé API, un **moteur de secours à base de règles** prend le relais afin
  que la chaîne (audio, interface) reste testable hors ligne.
- Le connecteur X-Plane utilise le protocole RREF pur (stdlib `socket`/`struct`),
  aucune dépendance externe.
