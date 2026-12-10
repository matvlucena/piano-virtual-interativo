"""Interface gráfica (botões, barra de progresso, oitava do PC e seleção de partitura)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import pygame

from src.leitor_partitura import LeitorPartitura
from src.reprodutor import Reprodutor
from src.teclado import Teclado


def _formatar_tempo(segundos: float) -> str:
    segundos_int = max(0, int(segundos))
    minutos, seg = divmod(segundos_int, 60)
    return f"{minutos:02d}:{seg:02d}"


def _abrir_dialogo_arquivo(pasta_inicial: Path) -> str | None:
    """Abre o seletor nativo de arquivos do sistema usando tkinter."""
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError:
        return None

    raiz = tk.Tk()
    raiz.withdraw()
    raiz.attributes("-topmost", True)
    try:
        caminho = filedialog.askopenfilename(
            title="Selecionar Partitura (MusicXML, MIDI ou PDF)",
            initialdir=str(pasta_inicial) if pasta_inicial.exists() else None,
            filetypes=[
                ("Partituras suportadas", "*.musicxml *.xml *.mxl *.mid *.midi *.pdf"),
                ("MusicXML", "*.musicxml *.xml *.mxl"),
                ("MIDI", "*.mid *.midi"),
                ("PDF (OMR via Audiveris)", "*.pdf"),
                ("Todos os arquivos", "*.*"),
            ],
        )
    finally:
        raiz.destroy()

    return caminho or None


@dataclass
class Botao:
    """Botão clicável simples para a interface Pygame."""

    rect: pygame.Rect
    rotulo: str
    acao: Callable[[], None]
    cor_fundo: tuple[int, int, int] = (52, 60, 78)
    cor_hover: tuple[int, int, int] = (68, 79, 102)
    cor_texto: tuple[int, int, int] = (242, 246, 252)
    habilitado: bool = True

    def desenhar(
        self,
        superficie: pygame.Surface,
        fonte: pygame.font.Font,
        pos_mouse: tuple[int, int],
    ) -> None:
        hover = self.habilitado and self.rect.collidepoint(pos_mouse)
        if not self.habilitado:
            cor = (38, 42, 54)
            cor_txt = (120, 128, 145)
        else:
            cor = self.cor_hover if hover else self.cor_fundo
            cor_txt = self.cor_texto

        pygame.draw.rect(superficie, cor, self.rect, border_radius=8)
        pygame.draw.rect(superficie, (86, 98, 122), self.rect, width=1, border_radius=8)

        surf_txt = fonte.render(self.rotulo, True, cor_txt)
        superficie.blit(surf_txt, surf_txt.get_rect(center=self.rect.center))

    def clicou(self, pos: tuple[int, int]) -> bool:
        return self.habilitado and self.rect.collidepoint(pos)


class Interface:
    """Gerencia o painel superior de controles, seleção de arquivo e barra de progresso."""

    def __init__(
        self,
        rect: pygame.Rect,
        leitor: LeitorPartitura,
        reprodutor: Reprodutor,
        teclado: Teclado,
        pasta_exemplos: Path,
    ) -> None:
        self.rect = rect
        self.leitor = leitor
        self.reprodutor = reprodutor
        self.teclado = teclado
        self.pasta_exemplos = pasta_exemplos

        self.mensagem_status: str = (
            "Piano tradicional de 88 teclas (A0–C8). Use mouse, teclado do PC (←/→ muda oitava) ou carregue uma partitura."
        )
        self.status_erro: bool = False

        self.fonte_titulo = pygame.font.SysFont("segoeui", 21, bold=True)
        self.fonte_subtitulo = pygame.font.SysFont("segoeui", 15, bold=True)
        self.fonte_botao = pygame.font.SysFont("segoeui", 13, bold=True)
        self.fonte_info = pygame.font.SysFont("segoeui", 13)
        self.fonte_mono = pygame.font.SysFont("consolas", 13, bold=True)

        self.rect_barra_progresso = pygame.Rect(
            self.rect.left + 24,
            self.rect.top + 114,
            self.rect.width - 170,
            14,
        )

        self._botoes: list[Botao] = []
        self._botao_play: Botao
        self._botao_parar: Botao
        self._rect_badge_vel: pygame.Rect
        self._rect_badge_oit: pygame.Rect
        self._construir_botoes()

    def _construir_botoes(self) -> None:
        y = self.rect.top + 56
        x = self.rect.left + 24
        altura = 38

        btn_carregar = Botao(
            rect=pygame.Rect(x, y, 166, altura),
            rotulo="Carregar Partitura",
            acao=self._acao_carregar_arquivo,
            cor_fundo=(46, 114, 206),
            cor_hover=(62, 132, 226),
        )
        x += 176

        self._botao_play = Botao(
            rect=pygame.Rect(x, y, 96, altura),
            rotulo="Play",
            acao=self.reprodutor.alternar_play_pausa,
            cor_fundo=(38, 152, 92),
            cor_hover=(48, 176, 108),
        )
        x += 106

        self._botao_parar = Botao(
            rect=pygame.Rect(x, y, 80, altura),
            rotulo="Parar",
            acao=self.reprodutor.parar,
            cor_fundo=(176, 66, 66),
            cor_hover=(202, 80, 80),
        )
        x += 96

        btn_vel_menos = Botao(
            rect=pygame.Rect(x, y, 52, altura),
            rotulo="Vel -",
            acao=lambda: self.reprodutor.alterar_velocidade(-0.25),
        )
        self._rect_badge_vel = pygame.Rect(btn_vel_menos.rect.right + 6, y, 60, altura)
        x = self._rect_badge_vel.right + 6

        btn_vel_mais = Botao(
            rect=pygame.Rect(x, y, 52, altura),
            rotulo="Vel +",
            acao=lambda: self.reprodutor.alterar_velocidade(0.25),
        )
        x = btn_vel_mais.rect.right + 16

        btn_oit_menos = Botao(
            rect=pygame.Rect(x, y, 54, altura),
            rotulo="Oit -",
            acao=lambda: self.teclado.alterar_oitava_pc(-1),
        )
        self._rect_badge_oit = pygame.Rect(btn_oit_menos.rect.right + 6, y, 76, altura)
        x = self._rect_badge_oit.right + 6

        btn_oit_mais = Botao(
            rect=pygame.Rect(x, y, 54, altura),
            rotulo="Oit +",
            acao=lambda: self.teclado.alterar_oitava_pc(1),
        )
        x = btn_oit_mais.rect.right + 18

        exemplos = [
            ("Ex.: Ode à Alegria", self.pasta_exemplos / "ode_a_alegria.musicxml"),
            ("Ex.: Mozart (K.265)", self.pasta_exemplos / "brilha_brilha_mozart.musicxml"),
        ]
        botoes_exemplos: list[Botao] = []
        for rotulo, caminho in exemplos:
            if caminho.exists():
                botoes_exemplos.append(
                    Botao(
                        rect=pygame.Rect(x, y, 160, altura),
                        rotulo=rotulo,
                        acao=lambda p=caminho: self.carregar_partitura(p),
                        cor_fundo=(56, 64, 84),
                        cor_hover=(74, 84, 110),
                    )
                )
                x += 170

        self._botoes = [
            btn_carregar,
            self._botao_play,
            self._botao_parar,
            btn_vel_menos,
            btn_vel_mais,
            btn_oit_menos,
            btn_oit_mais,
            *botoes_exemplos,
        ]

    def _acao_carregar_arquivo(self) -> None:
        self.reprodutor.pausar()
        caminho_str = _abrir_dialogo_arquivo(self.pasta_exemplos)
        if not caminho_str:
            return
        self.carregar_partitura(Path(caminho_str))

    def carregar_partitura(self, caminho: Path) -> bool:
        """Aciona LeitorPartitura e entrega os NotaEvento ao Reprodutor."""
        try:
            eventos = self.leitor.carregar(caminho)
        except Exception as exc:
            self.mensagem_status = f"Erro ao carregar '{caminho.name}': {exc}"
            self.status_erro = True
            return False

        self.reprodutor.carregar(eventos, nome=caminho.name)
        aviso = f" ({self.leitor.ultimo_aviso})" if self.leitor.ultimo_aviso else ""
        self.mensagem_status = (
            f"Partitura carregada: {caminho.name} — {len(eventos)} notas "
            f"({_formatar_tempo(self.reprodutor.duracao_total)}){aviso}"
        )
        self.status_erro = False
        return True

    def processar_evento(self, evento: pygame.event.Event) -> bool:
        """Processa cliques nos botões e na barra de progresso. Retorna True se consumido."""
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for botao in self._botoes:
                if botao.clicou(evento.pos):
                    botao.acao()
                    return True

            if self.reprodutor.tem_partitura and self.rect_barra_progresso.inflate(0, 12).collidepoint(
                evento.pos
            ):
                fracao = (evento.pos[0] - self.rect_barra_progresso.left) / max(
                    1, self.rect_barra_progresso.width
                )
                self.reprodutor.ir_para(fracao * self.reprodutor.duracao_total)
                return True

        return False

    def desenhar(
        self,
        superficie: pygame.Surface,
        notas_usuario: list[str],
    ) -> None:
        """Desenha o painel superior completo com controles, progresso e legendas."""
        pygame.draw.rect(superficie, (24, 28, 38), self.rect, border_radius=12)
        pygame.draw.rect(superficie, (52, 60, 78), self.rect, width=1, border_radius=12)

        self._botao_play.habilitado = self.reprodutor.tem_partitura
        self._botao_play.rotulo = "Pausar" if self.reprodutor.reproduzindo else "Play"
        self._botao_parar.habilitado = self.reprodutor.tem_partitura

        # Linha 1: Título + Nome da partitura + Notas ativas
        titulo_surf = self.fonte_titulo.render(
            "Piano Virtual — 88 Teclas (A0–C8)", True, (242, 246, 252)
        )
        superficie.blit(titulo_surf, (self.rect.left + 24, self.rect.top + 14))

        partitura_txt = f"Partitura: {self.reprodutor.nome_partitura}"
        partitura_surf = self.fonte_subtitulo.render(partitura_txt, True, (148, 198, 255))
        superficie.blit(partitura_surf, (self.rect.left + 410, self.rect.top + 19))

        notas_ativas = sorted(set(self.reprodutor.notas_em_execucao) | set(notas_usuario))
        texto_notas = "Notas: " + (", ".join(notas_ativas[:10]) if notas_ativas else "—")
        notas_surf = self.fonte_mono.render(texto_notas, True, (118, 228, 162))
        superficie.blit(
            notas_surf,
            (self.rect.right - notas_surf.get_width() - 24, self.rect.top + 20),
        )

        # Linha 2: Botões + Indicadores de velocidade e faixa de oitava do PC
        pos_mouse = pygame.mouse.get_pos()
        for botao in self._botoes:
            botao.desenhar(superficie, self.fonte_botao, pos_mouse)

        pygame.draw.rect(superficie, (34, 40, 54), self._rect_badge_vel, border_radius=8)
        pygame.draw.rect(superficie, (70, 82, 106), self._rect_badge_vel, width=1, border_radius=8)
        vel_surf = self.fonte_mono.render(f"{self.reprodutor.velocidade:.2f}x", True, (240, 244, 252))
        superficie.blit(vel_surf, vel_surf.get_rect(center=self._rect_badge_vel.center))

        pygame.draw.rect(superficie, (34, 40, 54), self._rect_badge_oit, border_radius=8)
        pygame.draw.rect(superficie, (70, 108, 166), self._rect_badge_oit, width=1, border_radius=8)
        oit_surf = self.fonte_mono.render(self.teclado.faixa_pc_texto, True, (148, 198, 255))
        superficie.blit(oit_surf, oit_surf.get_rect(center=self._rect_badge_oit.center))

        # Linha 3: Barra de progresso + tempo
        pygame.draw.rect(superficie, (42, 48, 64), self.rect_barra_progresso, border_radius=7)
        largura_preenchida = int(self.rect_barra_progresso.width * self.reprodutor.progresso)
        if largura_preenchida > 0:
            rect_preenchido = pygame.Rect(
                self.rect_barra_progresso.left,
                self.rect_barra_progresso.top,
                max(8, largura_preenchida),
                self.rect_barra_progresso.height,
            )
            pygame.draw.rect(superficie, (64, 214, 134), rect_preenchido, border_radius=7)

        tempo_txt = (
            f"{_formatar_tempo(self.reprodutor.tempo_atual)} / "
            f"{_formatar_tempo(self.reprodutor.duracao_total)}"
        )
        tempo_surf = self.fonte_mono.render(tempo_txt, True, (205, 214, 228))
        superficie.blit(
            tempo_surf,
            (self.rect_barra_progresso.right + 16, self.rect_barra_progresso.top - 1),
        )

        # Linha 4: Mensagem de status
        cor_status = (255, 134, 134) if self.status_erro else (178, 190, 210)
        status_curto = self.mensagem_status[:145] + ("..." if len(self.mensagem_status) > 145 else "")
        status_surf = self.fonte_info.render(status_curto, True, cor_status)
        superficie.blit(status_surf, (self.rect.left + 24, self.rect.top + 138))

        # Linha 5: Legenda de cores e atalhos
        y_leg = self.rect.top + 164
        pygame.draw.rect(superficie, (92, 173, 255), (self.rect.left + 24, y_leg + 3, 12, 12), border_radius=3)
        leg_usu = self.fonte_info.render("Você (Mouse/Teclado)", True, (186, 196, 214))
        superficie.blit(leg_usu, (self.rect.left + 42, y_leg))

        pygame.draw.rect(superficie, (64, 214, 134), (self.rect.left + 195, y_leg + 3, 12, 12), border_radius=3)
        leg_rep = self.fonte_info.render("Partitura (Reprodutor)", True, (186, 196, 214))
        superficie.blit(leg_rep, (self.rect.left + 213, y_leg))

        pygame.draw.circle(superficie, (214, 72, 72), (self.rect.left + 372, y_leg + 9), 4)
        leg_c4 = self.fonte_info.render("Dó Central (C4)", True, (186, 196, 214))
        superficie.blit(leg_c4, (self.rect.left + 382, y_leg))

        dica = "Espaço: Play/Pausa  |  Esc: Parar  |  ← / →: Deslocar oitava do PC  |  Barra azul: faixa ativa no PC"
        dica_surf = self.fonte_info.render(dica, True, (142, 154, 176))
        superficie.blit(dica_surf, (self.rect.right - dica_surf.get_width() - 24, y_leg))
