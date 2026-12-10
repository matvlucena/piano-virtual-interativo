"""Reprodutor temporal de eventos musicais com controle de Play/Pausa/Parar e velocidade."""

from __future__ import annotations

import pygame

from src.gerador_som import GeradorSom
from src.nota_evento import NotaEvento
from src.teclado import Teclado


class Reprodutor:
    """Percorre os NotaEvento no tempo, acionando áudio (GeradorSom) e visual (Teclado)."""

    VELOCIDADE_MIN = 0.25
    VELOCIDADE_MAX = 2.00

    def __init__(self, gerador_som: GeradorSom, teclado: Teclado) -> None:
        self.gerador_som = gerador_som
        self.teclado = teclado

        self.eventos: list[NotaEvento] = []
        self.nome_partitura: str = "Nenhuma partitura carregada"
        self.velocidade: float = 1.0

        self.reproduzindo: bool = False
        self.pausado: bool = False
        self.tempo_atual: float = 0.0
        self.duracao_total: float = 0.0

        self._ultimo_tick_ms: int = 0
        self._indice_proximo: int = 0
        self._notas_ativas: list[NotaEvento] = []

    @property
    def tem_partitura(self) -> bool:
        return len(self.eventos) > 0

    @property
    def progresso(self) -> float:
        if self.duracao_total <= 0.0:
            return 0.0
        return max(0.0, min(1.0, self.tempo_atual / self.duracao_total))

    @property
    def notas_em_execucao(self) -> list[str]:
        """Lista ordenada e sem duplicatas das notas atualmente soando na partitura."""
        vistos: set[str] = set()
        resultado: list[str] = []
        for ev in self._notas_ativas:
            if ev.nota not in vistos:
                vistos.add(ev.nota)
                resultado.append(ev.nota)
        return resultado

    def carregar(self, eventos: list[NotaEvento], nome: str = "Partitura") -> None:
        """Carrega uma nova lista de NotaEvento e reinicia o estado do reprodutor."""
        self.parar()
        self.eventos = sorted(eventos, key=lambda ev: (ev.inicio, ev.nota))
        self.nome_partitura = nome
        self.duracao_total = max((ev.fim for ev in self.eventos), default=0.0)
        self.tempo_atual = 0.0
        self._indice_proximo = 0

    def play(self) -> None:
        """Inicia ou retoma a reprodução da partitura."""
        if not self.tem_partitura:
            return
        if self.tempo_atual >= self.duracao_total and self.duracao_total > 0.0:
            self.tempo_atual = 0.0
            self._indice_proximo = 0

        self.reproduzindo = True
        self.pausado = False
        self._ultimo_tick_ms = pygame.time.get_ticks()

    def pausar(self) -> None:
        """Pausa a reprodução mantendo a posição atual na partitura."""
        if not self.reproduzindo:
            return
        self.reproduzindo = False
        self.pausado = True
        self._limpar_notas_ativas()
        self.gerador_som.parar_todos()

    def alternar_play_pausa(self) -> None:
        """Alterna entre reproduzir e pausar."""
        if self.reproduzindo:
            self.pausar()
        else:
            self.play()

    def parar(self) -> None:
        """Interrompe a reprodução e retorna ao início da partitura."""
        self.reproduzindo = False
        self.pausado = False
        self.tempo_atual = 0.0
        self._indice_proximo = 0
        self._limpar_notas_ativas()
        self.gerador_som.parar_todos()

    def definir_velocidade(self, nova_velocidade: float) -> None:
        """Define o multiplicador de velocidade entre 0.25x e 2.00x."""
        valor = round(float(nova_velocidade), 2)
        self.velocidade = max(self.VELOCIDADE_MIN, min(self.VELOCIDADE_MAX, valor))

    def alterar_velocidade(self, delta: float) -> None:
        """Ajusta a velocidade incrementalmente (ex.: +0.25 ou -0.25)."""
        self.definir_velocidade(self.velocidade + delta)

    def ir_para(self, tempo_segundos: float) -> None:
        """Move o cursor de reprodução para um instante específico em segundos."""
        if not self.tem_partitura:
            return

        estava_tocando = self.reproduzindo
        self._limpar_notas_ativas()
        self.gerador_som.parar_todos()

        self.tempo_atual = max(0.0, min(self.duracao_total, float(tempo_segundos)))

        # Avança o índice para a primeira nota a partir do novo instante
        idx = 0
        while idx < len(self.eventos) and self.eventos[idx].inicio < self.tempo_atual:
            idx += 1
        self._indice_proximo = idx

        if estava_tocando:
            self._ultimo_tick_ms = pygame.time.get_ticks()

    def _limpar_notas_ativas(self) -> None:
        self._notas_ativas.clear()
        self.teclado.limpar_destaques()

    def atualizar(self) -> None:
        """Atualiza o relógio interno, dispara notas no tempo e atualiza os destaques."""
        if not self.reproduzindo or not self.tem_partitura:
            return

        agora_ms = pygame.time.get_ticks()
        dt_real = max(0.0, (agora_ms - self._ultimo_tick_ms) / 1000.0)
        # Limita saltos grandes (ex.: janela arrastada no Windows)
        dt_real = min(dt_real, 0.15)
        self._ultimo_tick_ms = agora_ms

        self.tempo_atual += dt_real * self.velocidade

        # 1. Remove notas que terminaram
        restantes: list[NotaEvento] = []
        for ev in self._notas_ativas:
            if self.tempo_atual >= ev.fim:
                self.teclado.destacar_nota(ev.nota, False)
            else:
                restantes.append(ev)
        self._notas_ativas = restantes

        # 2. Dispara novas notas cujo início foi alcançado
        total = len(self.eventos)
        while self._indice_proximo < total:
            ev = self.eventos[self._indice_proximo]
            if ev.inicio > self.tempo_atual:
                break

            duracao_real = ev.duracao / self.velocidade
            self.gerador_som.tocar(ev.nota, volume=ev.intensidade, duracao_segundos=duracao_real)
            self.teclado.destacar_nota(ev.nota, True)
            self._notas_ativas.append(ev)
            self._indice_proximo += 1

        # 3. Encerra ao concluir todas as notas
        if self._indice_proximo >= total and not self._notas_ativas:
            self.reproduzindo = False
            self.pausado = False
            self.tempo_atual = self.duracao_total
