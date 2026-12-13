"""Classe principal App que integra todas as classes do piano virtual de 88 teclas."""

from __future__ import annotations

from pathlib import Path
import sys

import pygame

from src.gerador_som import GeradorSom
from src.interface import Interface
from src.leitor_partitura import LeitorPartitura
from src.reprodutor import Reprodutor
from src.teclado import Teclado


class App:
    """Coordena a janela Pygame, o laço principal e a integração entre os módulos."""

    # 1300 px para 52 teclas brancas (25 px exatos por tecla branca) + 28 px de margem lateral
    LARGURA = 1356
    ALTURA = 492
    FPS = 60
    COR_FUNDO = (14, 17, 24)

    def __init__(self, pasta_raiz: Path | None = None) -> None:
        if pasta_raiz is not None:
            self.pasta_raiz = pasta_raiz
        elif getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            self.pasta_raiz = Path(getattr(sys, "_MEIPASS"))
        else:
            self.pasta_raiz = Path(__file__).resolve().parent.parent
        self.pasta_exemplos = self.pasta_raiz / "exemplos"

        # Inicializa o mixer antes do pygame.init() para menor latência de áudio
        pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)
        pygame.init()
        pygame.display.set_caption("Piano Virtual Interativo (88 Teclas) — Python + Pygame")

        self.tela = pygame.display.set_mode((self.LARGURA, self.ALTURA))
        self.relogio = pygame.time.Clock()
        self.executando = True

        # Composição das classes: piano tradicional completo de 88 teclas (A0–C8)
        self.gerador_som = GeradorSom()

        rect_interface = pygame.Rect(20, 16, self.LARGURA - 40, 192)
        rect_teclado = pygame.Rect(28, 232, 1300, 228)

        self.teclado = Teclado(
            gerador_som=self.gerador_som,
            rect=rect_teclado,
            oitava_pc_inicial=3,
        )
        self.leitor_partitura = LeitorPartitura()
        self.reprodutor = Reprodutor(
            gerador_som=self.gerador_som,
            teclado=self.teclado,
        )
        self.interface = Interface(
            rect=rect_interface,
            leitor=self.leitor_partitura,
            reprodutor=self.reprodutor,
            teclado=self.teclado,
            pasta_exemplos=self.pasta_exemplos,
        )

        self._carregar_exemplo_inicial()

    def _carregar_exemplo_inicial(self) -> None:
        """Carrega automaticamente a partitura de demonstração inicial, se disponível."""
        exemplo_padrao = self.pasta_exemplos / "ode_a_alegria.musicxml"
        if exemplo_padrao.exists():
            self.interface.carregar_partitura(exemplo_padrao)

    def _processar_eventos(self) -> None:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                self.executando = False
                return

            # Atalhos globais de reprodução
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_SPACE:
                    self.reprodutor.alternar_play_pausa()
                    continue
                if evento.key == pygame.K_ESCAPE:
                    self.reprodutor.parar()
                    continue

            # Interface tem prioridade sobre cliques no painel superior
            consumido = self.interface.processar_evento(evento)
            if not consumido:
                self.teclado.processar_evento(evento)

    def _atualizar(self) -> None:
        self.reprodutor.atualizar()

    def _desenhar(self) -> None:
        self.tela.fill(self.COR_FUNDO)
        self.interface.desenhar(
            self.tela,
            notas_usuario=self.teclado.notas_pressionadas_usuario(),
        )
        self.teclado.desenhar(self.tela)
        pygame.display.flip()

    def executar(self) -> None:
        """Inicia o laço principal do aplicativo."""
        try:
            while self.executando:
                self._processar_eventos()
                self._atualizar()
                self._desenhar()
                self.relogio.tick(self.FPS)
        finally:
            self.reprodutor.parar()
            pygame.quit()


def executar_app() -> None:
    """Função utilitária para iniciar o aplicativo a partir do main.py."""
    app = App()
    app.executar()


if __name__ == "__main__":
    executar_app()
    sys.exit(0)
