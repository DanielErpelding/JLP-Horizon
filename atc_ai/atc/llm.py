"""Client LLM (Anthropic) qui génère les transmissions du contrôleur.

Utilise le SDK officiel ``anthropic`` et le modèle Claude Opus 5 avec pensée
adaptative. Si le SDK n'est pas installé ou qu'aucune clé n'est configurée, on
bascule sur un moteur de secours à base de règles pour que le programme reste
fonctionnel hors ligne.

    pip install anthropic
    export ANTHROPIC_API_KEY=...   (ou `ant auth login`)
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .phraseology import SYSTEM_PROMPT

try:
    import anthropic  # type: ignore

    _ANTHROPIC_AVAILABLE = True
except Exception:  # pragma: no cover - dépend de l'environnement
    anthropic = None  # type: ignore
    _ANTHROPIC_AVAILABLE = False


# Historique : liste de tuples (rôle, texte) où rôle ∈ {"user", "assistant"}.
Turn = Tuple[str, str]


class ATCBrain:
    """Enveloppe le LLM et maintient l'historique de la conversation radio."""

    def __init__(
        self,
        model: str = "claude-opus-5",
        effort: str = "low",
        max_history: int = 20,
        api_key: Optional[str] = None,
    ) -> None:
        self.model = model
        self.effort = effort
        self.max_history = max_history
        self._history: List[Turn] = []
        self._client = None
        self._online = False

        if _ANTHROPIC_AVAILABLE:
            try:
                # Le constructeur sans argument résout la clé via
                # ANTHROPIC_API_KEY ou un profil `ant auth login`.
                self._client = (
                    anthropic.Anthropic(api_key=api_key)
                    if api_key
                    else anthropic.Anthropic()
                )
                self._online = True
            except Exception:  # pragma: no cover
                self._client = None
                self._online = False

    @property
    def online(self) -> bool:
        """True si le LLM Anthropic est réellement disponible."""
        return self._online

    def reset(self) -> None:
        """Efface l'historique radio (nouveau vol)."""
        self._history.clear()

    def respond(self, pilot_text: str, state_block: str) -> str:
        """Génère la transmission du contrôleur en réponse au pilote."""
        self._history.append(("user", pilot_text))
        self._trim()

        if self._online and self._client is not None:
            try:
                reply = self._call_llm(state_block)
            except Exception as exc:  # pragma: no cover - réseau/API
                reply = f"(ATC hors ligne : {exc}) " + _fallback_reply(pilot_text)
        else:
            reply = _fallback_reply(pilot_text)

        self._history.append(("assistant", reply))
        return reply

    def _call_llm(self, state_block: str) -> str:
        assert self._client is not None
        # On préfixe le dernier tour utilisateur par le bloc d'état courant.
        messages = []
        for i, (role, text) in enumerate(self._history):
            content = text
            if role == "user" and i == len(self._history) - 1:
                content = f"{state_block}\nTRANSMISSION PILOTE : {text}"
            messages.append({"role": role, "content": content})

        response = self._client.messages.create(
            model=self.model,
            max_tokens=400,
            system=SYSTEM_PROMPT,
            thinking={"type": "adaptive"},
            output_config={"effort": self.effort},
            messages=messages,
        )
        parts = [b.text for b in response.content if getattr(b, "type", "") == "text"]
        return " ".join(p.strip() for p in parts if p).strip()

    def _trim(self) -> None:
        if len(self._history) > self.max_history:
            self._history = self._history[-self.max_history :]


def _fallback_reply(pilot_text: str) -> str:
    """Moteur de secours minimal, sans LLM, à base de mots-clés.

    Suffisant pour tester la chaîne audio/UI hors ligne — pas un vrai contrôleur.
    """
    t = pilot_text.lower()
    if any(k in t for k in ("taxi", "roulage", "pushback", "repoussage")):
        return "Roger, taxi to runway via taxiway Alpha, hold short."
    if any(k in t for k in ("takeoff", "décollage", "cleared for takeoff")):
        return "Wind calm, runway two five, cleared for takeoff."
    if any(k in t for k in ("climb", "montée", "flight level")):
        return "Climb and maintain flight level one zero zero, contact departure."
    if any(k in t for k in ("descend", "descente")):
        return "Descend and maintain five thousand, expect ILS approach."
    if any(k in t for k in ("radio check", "test", "essai radio")):
        return "Read you five by five."
    if any(k in t for k in ("clearance", "ifr", "autorisation")):
        return "Cleared to destination as filed, squawk four six two five."
    return "Say again your request."
