"""Síntese e reprodução das 88 notas de um piano tradicional (A0–C8) com NumPy e pygame.mixer."""

from __future__ import annotations

import numpy as np
import pygame

from src.nota_evento import midi_para_nota, normalizar_nota, nota_para_midi


class GeradorSom:
    """Gera ondas sonoras por síntese aditiva e reproduz cada nota via pygame.mixer."""

    TAXA_AMOSTRAGEM = 44100
    DURACAO_PADRAO = 2.0  # segundos
    MIDI_INICIO_PIANO_88 = 21  # A0 (27.50 Hz)
    MIDI_FIM_PIANO_88 = 108    # C8 (4186.01 Hz)

    def __init__(
        self,
        midi_inicio: int = MIDI_INICIO_PIANO_88,
        midi_fim: int = MIDI_FIM_PIANO_88,
    ) -> None:
        self._mixer_disponivel = pygame.mixer.get_init() is not None
        if not self._mixer_disponivel:
            try:
                pygame.mixer.init(
                    frequency=self.TAXA_AMOSTRAGEM,
                    size=-16,
                    channels=2,
                    buffer=512,
                )
                self._mixer_disponivel = True
            except pygame.error:
                self._mixer_disponivel = False

        if self._mixer_disponivel:
            mixer_cfg = pygame.mixer.get_init()
            self._taxa = mixer_cfg[0] if mixer_cfg else self.TAXA_AMOSTRAGEM
            self._canais = mixer_cfg[2] if mixer_cfg else 2
            pygame.mixer.set_num_channels(48)
        else:
            self._taxa = self.TAXA_AMOSTRAGEM
            self._canais = 2

        self._cache: dict[str, pygame.mixer.Sound] = {}
        if self._mixer_disponivel:
            self._pre_gerar_notas(midi_inicio, midi_fim)

    def _pre_gerar_notas(self, midi_inicio: int, midi_fim: int) -> None:
        """Pré-sintetiza todas as 88 notas do piano (A0–C8) para evitar latência."""
        for midi in range(midi_inicio, midi_fim + 1):
            nota = midi_para_nota(midi)
            self._cache[nota] = self._criar_som(nota)

    @staticmethod
    def calcular_frequencia(nota: str) -> float:
        """Calcula a frequência em Hz (temperamento igual, A4 = 440 Hz)."""
        midi = nota_para_midi(nota)
        return 440.0 * (2.0 ** ((midi - 69) / 12.0))

    def _sintetizar_onda(self, frequencia: float, duracao: float, midi: int) -> np.ndarray:
        """Gera uma onda com harmônicos e decaimento ajustados à região do piano."""
        num_amostras = int(self._taxa * duracao)
        t = np.linspace(0.0, duracao, num_amostras, endpoint=False, dtype=np.float64)

        # Fator de altura (0.0 em A0 -> 1.0 em C8) para ajustar timbre e decaimento
        fator_altura = max(0.0, min(1.0, (midi - 21) / 87.0))
        escala_decaimento = 0.72 + 1.35 * fator_altura

        # Notas muito graves ganham harmônicos extras para soar bem em alto-falantes comuns
        if midi < 48:
            harmonicos = (
                (1.0, 0.75, 1.4 * escala_decaimento),
                (2.0, 0.65, 2.0 * escala_decaimento),
                (3.0, 0.42, 2.8 * escala_decaimento),
                (4.0, 0.28, 3.8 * escala_decaimento),
                (5.0, 0.16, 5.0 * escala_decaimento),
                (6.0, 0.09, 6.2 * escala_decaimento),
            )
        else:
            harmonicos = (
                (1.0, 1.00, 1.8 * escala_decaimento),
                (2.0, 0.42, 3.2 * escala_decaimento),
                (3.0, 0.20, 4.8 * escala_decaimento),
                (4.0, 0.10, 6.5 * escala_decaimento),
                (5.0, 0.05, 8.2 * escala_decaimento),
            )

        onda = np.zeros(num_amostras, dtype=np.float64)
        for mult, amp, decaimento in harmonicos:
            freq_h = frequencia * mult
            if freq_h < self._taxa * 0.45:  # evita aliasing
                onda += amp * np.sin(2.0 * np.pi * freq_h * t) * np.exp(-decaimento * t)

        # Ataque suave (7 ms) para evitar estalo inicial
        amostras_ataque = max(1, int(0.007 * self._taxa))
        onda[:amostras_ataque] *= np.linspace(0.0, 1.0, amostras_ataque)

        # Fade-out suave no final (40 ms) para evitar estalo ao encerrar
        amostras_fade = min(num_amostras, int(0.040 * self._taxa))
        onda[-amostras_fade:] *= np.linspace(1.0, 0.0, amostras_fade)

        # Normalização segura para int16 (com folga para acordes simultâneos)
        pico = float(np.max(np.abs(onda)))
        if pico > 0.0:
            onda = (onda / pico) * 0.34

        amostras_int16 = np.int16(np.clip(onda * 32767.0, -32768, 32767))

        if self._canais == 2:
            return np.ascontiguousarray(np.column_stack((amostras_int16, amostras_int16)))
        return np.ascontiguousarray(amostras_int16)

    def _criar_som(self, nota: str) -> pygame.mixer.Sound:
        midi = nota_para_midi(nota)
        frequencia = 440.0 * (2.0 ** ((midi - 69) / 12.0))
        buffer_audio = self._sintetizar_onda(frequencia, self.DURACAO_PADRAO, midi)
        return pygame.sndarray.make_sound(buffer_audio)

    def obter_som(self, nota: str) -> pygame.mixer.Sound | None:
        """Retorna o objeto Sound em cache ou o sintetiza sob demanda."""
        if not self._mixer_disponivel:
            return None
        nota_norm = normalizar_nota(nota)
        if nota_norm not in self._cache:
            self._cache[nota_norm] = self._criar_som(nota_norm)
        return self._cache[nota_norm]

    def tocar(
        self,
        nota: str,
        volume: float = 0.8,
        duracao_segundos: float | None = None,
    ) -> pygame.mixer.Channel | None:
        """Reproduz a nota especificada, com controle opcional de volume e duração."""
        som = self.obter_som(nota)
        if som is None:
            return None

        canal = pygame.mixer.find_channel(True)
        if canal is None:
            return None

        vol = max(0.05, min(1.0, float(volume)))
        canal.set_volume(vol)

        if duracao_segundos is not None and duracao_segundos > 0:
            maxtime_ms = int(min(self.DURACAO_PADRAO, duracao_segundos + 0.18) * 1000)
            canal.play(som, maxtime=max(80, maxtime_ms))
        else:
            canal.play(som)
        return canal

    def parar_todos(self) -> None:
        """Interrompe imediatamente todos os sons em execução."""
        if self._mixer_disponivel:
            pygame.mixer.stop()
