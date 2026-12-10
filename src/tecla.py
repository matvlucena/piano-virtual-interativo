"""Representação visual e de estado de uma única tecla do piano virtual de 88 teclas."""

from __future__ import annotations

import pygame


class Tecla:
    """Representa uma tecla individual (nota, posição, cor e estado visual)."""

    # Paleta de cores
    COR_BRANCA = (248, 249, 252)
    COR_BRANCA_BORDA = (152, 158, 172)
    COR_BRANCA_USUARIO = (92, 173, 255)
    COR_BRANCA_REPRODUTOR = (64, 214, 134)
    COR_BRANCA_AMBOS = (250, 198, 72)

    COR_PRETA = (28, 32, 40)
    COR_PRETA_BORDA = (12, 15, 20)
    COR_PRETA_USUARIO = (44, 122, 214)
    COR_PRETA_REPRODUTOR = (32, 170, 98)
    COR_PRETA_AMBOS = (218, 162, 34)

    def __init__(
        self,
        nota: str,
        rect: pygame.Rect,
        eh_preta: bool,
        tecla_pc: str = "",
    ) -> None:
        self.nota = nota
        self.rect = rect
        self.eh_preta = eh_preta
        self.tecla_pc = tecla_pc
        self.pressionada_usuario = False
        self.destacada_reprodutor = False

    @property
    def ativa(self) -> bool:
        """Indica se a tecla está visualmente pressionada ou destacada."""
        return self.pressionada_usuario or self.destacada_reprodutor

    @property
    def eh_do(self) -> bool:
        """Indica se a tecla é uma nota Dó natural (C1–C8)."""
        return not self.eh_preta and self.nota.startswith("C")

    @property
    def eh_do_central(self) -> bool:
        """Indica se a tecla é o Dó central (C4)."""
        return self.nota == "C4"

    def _cor_atual(self) -> tuple[int, int, int]:
        if self.eh_preta:
            if self.pressionada_usuario and self.destacada_reprodutor:
                return self.COR_PRETA_AMBOS
            if self.pressionada_usuario:
                return self.COR_PRETA_USUARIO
            if self.destacada_reprodutor:
                return self.COR_PRETA_REPRODUTOR
            return self.COR_PRETA

        if self.pressionada_usuario and self.destacada_reprodutor:
            return self.COR_BRANCA_AMBOS
        if self.pressionada_usuario:
            return self.COR_BRANCA_USUARIO
        if self.destacada_reprodutor:
            return self.COR_BRANCA_REPRODUTOR
        return self.COR_BRANCA

    def contem_ponto(self, ponto: tuple[int, int]) -> bool:
        """Verifica se o ponto (x, y) do mouse está sobre a tecla."""
        return self.rect.collidepoint(ponto)

    def desenhar(
        self,
        superficie: pygame.Surface,
        fonte_nota: pygame.font.Font,
        fonte_atalho: pygame.font.Font,
    ) -> None:
        """Desenha a tecla na tela com rótulo adaptado às 88 teclas e atalho do PC."""
        cor = self._cor_atual()
        raio = 3 if self.eh_preta else 5

        pygame.draw.rect(
            superficie,
            cor,
            self.rect,
            border_bottom_left_radius=raio,
            border_bottom_right_radius=raio,
        )

        # Efeito sutil de profundidade
        if not self.eh_preta and not self.ativa:
            faixa_inferior = pygame.Rect(
                self.rect.left + 1,
                self.rect.bottom - 7,
                max(1, self.rect.width - 2),
                6,
            )
            pygame.draw.rect(
                superficie,
                (226, 230, 238),
                faixa_inferior,
                border_bottom_left_radius=3,
                border_bottom_right_radius=3,
            )
        elif self.eh_preta and not self.ativa and self.rect.width >= 10:
            reflexo = pygame.Rect(
                self.rect.left + 2,
                self.rect.top + 3,
                self.rect.width - 4,
                max(4, self.rect.height - 14),
            )
            pygame.draw.rect(superficie, (46, 52, 64), reflexo, border_radius=2)

        cor_borda = self.COR_PRETA_BORDA if self.eh_preta else self.COR_BRANCA_BORDA
        pygame.draw.rect(
            superficie,
            cor_borda,
            self.rect,
            width=1,
            border_bottom_left_radius=raio,
            border_bottom_right_radius=raio,
        )

        # Rótulos limpos para teclado compacto de 88 teclas
        if self.eh_preta:
            if self.tecla_pc:
                cor_pc = (210, 220, 235) if not self.ativa else (255, 255, 255)
                surf_pc = fonte_atalho.render(self.tecla_pc, True, cor_pc)
                rect_pc = surf_pc.get_rect(centerx=self.rect.centerx, bottom=self.rect.bottom - 5)
                superficie.blit(surf_pc, rect_pc)
        else:
            # Atalho do teclado do PC (quando esta tecla está na faixa ativa)
            if self.tecla_pc:
                cor_pc = (72, 118, 186) if not self.ativa else (16, 26, 44)
                surf_pc = fonte_atalho.render(self.tecla_pc, True, cor_pc)
                rect_pc = surf_pc.get_rect(centerx=self.rect.centerx, bottom=self.rect.bottom - 24)
                superficie.blit(surf_pc, rect_pc)

            # Marcador discreto no Dó central (C4)
            if self.eh_do_central:
                pygame.draw.circle(
                    superficie,
                    (214, 72, 72) if not self.ativa else (28, 36, 50),
                    (self.rect.centerx, self.rect.bottom - 40),
                    3,
                )

            # Exibe nota completa nos Dós (C1–C8) e em A0; nas demais, exibe a letra
            exibir_completo = self.eh_do or self.nota == "A0"
            texto_nota = self.nota if exibir_completo else self.nota[0]
            if exibir_completo:
                cor_txt = (30, 38, 52) if not self.ativa else (12, 18, 28)
            else:
                cor_txt = (145, 152, 166) if not self.ativa else (24, 30, 42)

            surf_nota = fonte_nota.render(texto_nota, True, cor_txt)
            rect_nota = surf_nota.get_rect(centerx=self.rect.centerx, bottom=self.rect.bottom - 6)
            superficie.blit(surf_nota, rect_nota)
