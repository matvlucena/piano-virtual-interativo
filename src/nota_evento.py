"""Estrutura de dados para representar uma nota extraída de uma partitura."""

from __future__ import annotations

from dataclasses import dataclass
import re

NOTAS_CROMATICAS = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

_OFFSETS_BASE = {
    "C": 0,
    "D": 2,
    "E": 4,
    "F": 5,
    "G": 7,
    "A": 9,
    "B": 11,
}

_PADRAO_NOTA = re.compile(r"^\s*([A-Ga-g])\s*([#b\-♯♭]*)\s*(-?\d+)\s*$")


def nota_para_midi(nota: str) -> int:
    """Converte um nome de nota (ex.: 'C4', 'Bb3', 'F#5', 'B-4') em número MIDI."""
    match = _PADRAO_NOTA.match(nota)
    if not match:
        raise ValueError(f"Formato de nota inválido: '{nota}'")

    letra = match.group(1).upper()
    acidentes = match.group(2)
    oitava = int(match.group(3))

    alteracao = 0
    for ch in acidentes:
        if ch in ("#", "♯"):
            alteracao += 1
        elif ch in ("b", "-", "♭"):
            alteracao -= 1

    return (oitava + 1) * 12 + _OFFSETS_BASE[letra] + alteracao


def midi_para_nota(midi: int) -> str:
    """Converte um número MIDI (ex.: 60) no nome padronizado com sustenido (ex.: 'C4')."""
    oitava = (midi // 12) - 1
    nome = NOTAS_CROMATICAS[midi % 12]
    return f"{nome}{oitava}"


def normalizar_nota(nota: str) -> str:
    """Normaliza qualquer representação de nota (bemóis, enarmônicos) para padrão com '#'."""
    return midi_para_nota(nota_para_midi(nota))


@dataclass(frozen=True)
class NotaEvento:
    """Representa um evento musical (nota, tempo de início e duração em segundos)."""

    nota: str
    inicio: float
    duracao: float
    intensidade: float = 0.8

    def __post_init__(self) -> None:
        object.__setattr__(self, "nota", normalizar_nota(self.nota))
        object.__setattr__(self, "inicio", max(0.0, float(self.inicio)))
        object.__setattr__(self, "duracao", max(0.05, float(self.duracao)))
        object.__setattr__(self, "intensidade", max(0.05, min(1.0, float(self.intensidade))))

    @property
    def fim(self) -> float:
        """Instante final (em segundos) em que a nota deixa de soar."""
        return self.inicio + self.duracao
