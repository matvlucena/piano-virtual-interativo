"""Teclado virtual tradicional de 88 teclas (A0–C8) com mouse e teclado do PC."""

from __future__ import annotations

import pygame

from src.gerador_som import GeradorSom
from src.nota_evento import midi_para_nota, normalizar_nota
from src.tecla import Tecla

# Mapeamento relativo em semitons a partir do Dó da oitava-base do teclado do PC (3 oitavas = 36 teclas)
_LAYOUT_PC_SEMITONS: tuple[tuple[int, int, str], ...] = (
    # Oitava base (+0): fileira inferior Z–M + pretas S, D, G, H, J
    (pygame.K_z, 0, "Z"),
    (pygame.K_s, 1, "S"),
    (pygame.K_x, 2, "X"),
    (pygame.K_d, 3, "D"),
    (pygame.K_c, 4, "C"),
    (pygame.K_v, 5, "V"),
    (pygame.K_g, 6, "G"),
    (pygame.K_b, 7, "B"),
    (pygame.K_h, 8, "H"),
    (pygame.K_n, 9, "N"),
    (pygame.K_j, 10, "J"),
    (pygame.K_m, 11, "M"),
    # Oitava base + 1: fileira Q–U + pretas 2, 3, 5, 6, 7
    (pygame.K_q, 12, "Q"),
    (pygame.K_2, 13, "2"),
    (pygame.K_w, 14, "W"),
    (pygame.K_3, 15, "3"),
    (pygame.K_e, 16, "E"),
    (pygame.K_r, 17, "R"),
    (pygame.K_5, 18, "5"),
    (pygame.K_t, 19, "T"),
    (pygame.K_6, 20, "6"),
    (pygame.K_y, 21, "Y"),
    (pygame.K_7, 22, "7"),
    (pygame.K_u, 23, "U"),
    # Oitava base + 2: I, O, P, K, L, ',', '.' + pretas 9, 0, '-', '=', 8
    (pygame.K_i, 24, "I"),
    (pygame.K_9, 25, "9"),
    (pygame.K_o, 26, "O"),
    (pygame.K_0, 27, "0"),
    (pygame.K_p, 28, "P"),
    (pygame.K_k, 29, "K"),
    (pygame.K_MINUS, 30, "-"),
    (pygame.K_l, 31, "L"),
    (pygame.K_EQUALS, 32, "="),
    (pygame.K_COMMA, 33, ","),
    (pygame.K_8, 34, "8"),
    (pygame.K_PERIOD, 35, "."),
)


class Teclado:
    """Gerencia o piano tradicional de 88 teclas (A0–C8: 52 brancas e 36 pretas)."""

    MIDI_INICIO = 21  # A0
    MIDI_FIM = 108    # C8
    OITAVA_PC_MIN = 0
    OITAVA_PC_MAX = 6

    def __init__(
        self,
        gerador_som: GeradorSom,
        rect: pygame.Rect,
        oitava_pc_inicial: int = 3,
    ) -> None:
        self.gerador_som = gerador_som
        self.rect = rect
        self.oitava_pc: int = max(self.OITAVA_PC_MIN, min(self.OITAVA_PC_MAX, oitava_pc_inicial))

        self.teclas_brancas: list[Tecla] = []
        self.teclas_pretas: list[Tecla] = []
        self.mapa_notas: dict[str, Tecla] = {}

        self._mapa_pc: dict[int, tuple[str, str]] = {}
        self._teclas_pc_pressionadas: set[int] = set()
        self._tecla_mouse_atual: Tecla | None = None
        self._mouse_pressionado: bool = False
        self._contagem_destaque: dict[str, int] = {}

        self.fonte_nota = pygame.font.SysFont("segoeui", 10, bold=True)
        self.fonte_atalho = pygame.font.SysFont("consolas", 9, bold=True)

        self._construir_teclas_88()
        self._atualizar_mapeamento_pc()

    @property
    def total_teclas(self) -> int:
        return len(self.teclas_brancas) + len(self.teclas_pretas)

    @property
    def faixa_pc_texto(self) -> str:
        """Retorna a faixa de notas atualmente mapeada ao teclado do PC (ex.: 'C3–B5')."""
        if not self._mapa_pc:
            return "—"
        notas_mapeadas = [nota for nota, _ in self._mapa_pc.values()]
        return f"{notas_mapeadas[0]}–{notas_mapeadas[-1]}"

    def _construir_teclas_88(self) -> None:
        """Constrói exatamente as 88 teclas do piano tradicional (A0 até C8)."""
        notas_midi = [(midi, midi_para_nota(midi)) for midi in range(self.MIDI_INICIO, self.MIDI_FIM + 1)]
        total_brancas = sum(1 for _, nota in notas_midi if "#" not in nota)  # 52

        largura_branca = self.rect.width / total_brancas
        altura_branca = self.rect.height
        largura_preta = max(10, round(largura_branca * 0.60))
        altura_preta = round(altura_branca * 0.62)

        indice_branca = 0
        borda_direita_ultima_branca = self.rect.left

        for _midi, nota in notas_midi:
            eh_preta = "#" in nota
            if not eh_preta:
                x = round(self.rect.left + indice_branca * largura_branca)
                prox_x = round(self.rect.left + (indice_branca + 1) * largura_branca)
                rect_branca = pygame.Rect(x, self.rect.top, max(1, prox_x - x), altura_branca)

                tecla_branca = Tecla(nota=nota, rect=rect_branca, eh_preta=False)
                self.teclas_brancas.append(tecla_branca)
                self.mapa_notas[nota] = tecla_branca

                borda_direita_ultima_branca = prox_x
                indice_branca += 1
            else:
                x_preta = round(borda_direita_ultima_branca - largura_preta / 2)
                rect_preta = pygame.Rect(x_preta, self.rect.top, largura_preta, altura_preta)

                tecla_preta = Tecla(nota=nota, rect=rect_preta, eh_preta=True)
                self.teclas_pretas.append(tecla_preta)
                self.mapa_notas[nota] = tecla_preta

    def _atualizar_mapeamento_pc(self) -> None:
        """Atualiza qual região de 3 oitavas das 88 teclas responde ao teclado do PC."""
        # Libera teclas eventualmente mantidas pelo PC antes de deslocar a oitava
        for codigo in list(self._teclas_pc_pressionadas):
            nota_antiga, _ = self._mapa_pc[codigo]
            tecla_antiga = self.mapa_notas.get(nota_antiga)
            if tecla_antiga is not None and self._tecla_mouse_atual is not tecla_antiga:
                tecla_antiga.pressionada_usuario = False
        self._teclas_pc_pressionadas.clear()

        for tecla in self.mapa_notas.values():
            tecla.tecla_pc = ""

        self._mapa_pc.clear()
        midi_base = (self.oitava_pc + 1) * 12  # Dó da oitava escolhida

        for codigo_tecla, semitom, rotulo in _LAYOUT_PC_SEMITONS:
            midi = midi_base + semitom
            if self.MIDI_INICIO <= midi <= self.MIDI_FIM:
                nota = midi_para_nota(midi)
                tecla = self.mapa_notas.get(nota)
                if tecla is not None:
                    self._mapa_pc[codigo_tecla] = (nota, rotulo)
                    tecla.tecla_pc = rotulo

    def alterar_oitava_pc(self, delta: int) -> None:
        """Desloca a janela de 3 oitavas do teclado do PC ao longo das 88 teclas."""
        nova = max(self.OITAVA_PC_MIN, min(self.OITAVA_PC_MAX, self.oitava_pc + delta))
        if nova != self.oitava_pc:
            self.oitava_pc = nova
            self._atualizar_mapeamento_pc()

    def _obter_tecla_em(self, pos: tuple[int, int]) -> Tecla | None:
        """Retorna a tecla sob o cursor, priorizando teclas pretas (sobrepostas)."""
        for tecla in self.teclas_pretas:
            if tecla.contem_ponto(pos):
                return tecla
        for tecla in self.teclas_brancas:
            if tecla.contem_ponto(pos):
                return tecla
        return None

    def _pressionar_tecla_usuario(self, tecla: Tecla) -> None:
        tecla.pressionada_usuario = True
        self.gerador_som.tocar(tecla.nota)

    def _soltar_tecla_usuario(self, tecla: Tecla) -> None:
        ainda_pressionada_pc = any(
            self._mapa_pc[k][0] == tecla.nota for k in self._teclas_pc_pressionadas
        )
        if not ainda_pressionada_pc and self._tecla_mouse_atual is not tecla:
            tecla.pressionada_usuario = False

    def processar_evento(self, evento: pygame.event.Event) -> None:
        """Processa eventos de mouse e teclado do computador."""
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_LEFT:
                self.alterar_oitava_pc(-1)
                return
            if evento.key == pygame.K_RIGHT:
                self.alterar_oitava_pc(1)
                return

            if evento.key in self._mapa_pc and evento.key not in self._teclas_pc_pressionadas:
                self._teclas_pc_pressionadas.add(evento.key)
                nota, _ = self._mapa_pc[evento.key]
                tecla = self.mapa_notas.get(nota)
                if tecla is not None:
                    self._pressionar_tecla_usuario(tecla)

        elif evento.type == pygame.KEYUP:
            if evento.key in self._teclas_pc_pressionadas:
                self._teclas_pc_pressionadas.discard(evento.key)
                nota, _ = self._mapa_pc[evento.key]
                tecla = self.mapa_notas.get(nota)
                if tecla is not None:
                    self._soltar_tecla_usuario(tecla)

        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            tecla = self._obter_tecla_em(evento.pos)
            if tecla is not None:
                self._mouse_pressionado = True
                self._tecla_mouse_atual = tecla
                self._pressionar_tecla_usuario(tecla)

        elif evento.type == pygame.MOUSEMOTION and self._mouse_pressionado:
            nova_tecla = self._obter_tecla_em(evento.pos)
            if nova_tecla is not self._tecla_mouse_atual:
                anterior = self._tecla_mouse_atual
                self._tecla_mouse_atual = nova_tecla
                if anterior is not None:
                    self._soltar_tecla_usuario(anterior)
                if nova_tecla is not None:
                    self._pressionar_tecla_usuario(nova_tecla)

        elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            if self._mouse_pressionado:
                self._mouse_pressionado = False
                anterior = self._tecla_mouse_atual
                self._tecla_mouse_atual = None
                if anterior is not None:
                    self._soltar_tecla_usuario(anterior)

    def destacar_nota(self, nota: str, ativo: bool) -> None:
        """Destaca ou remove o destaque automático de uma nota (usado pelo Reprodutor)."""
        try:
            nota_norm = normalizar_nota(nota)
        except ValueError:
            return

        tecla = self.mapa_notas.get(nota_norm)
        if tecla is None:
            return

        atual = self._contagem_destaque.get(nota_norm, 0)
        if ativo:
            atual += 1
        else:
            atual = max(0, atual - 1)
        self._contagem_destaque[nota_norm] = atual
        tecla.destacada_reprodutor = atual > 0

    def limpar_destaques(self) -> None:
        """Remove todos os destaques automáticos das teclas."""
        self._contagem_destaque.clear()
        for tecla in self.mapa_notas.values():
            tecla.destacada_reprodutor = False

    def notas_pressionadas_usuario(self) -> list[str]:
        """Retorna as notas atualmente pressionadas pelo usuário."""
        return [t.nota for t in self.mapa_notas.values() if t.pressionada_usuario]

    def _desenhar_indicador_faixa_pc(self, superficie: pygame.Surface) -> None:
        """Desenha uma barra discreta acima das teclas atualmente mapeadas ao teclado do PC."""
        teclas_mapeadas = [t for t in self.mapa_notas.values() if t.tecla_pc]
        if not teclas_mapeadas:
            return
        x_ini = min(t.rect.left for t in teclas_mapeadas)
        x_fim = max(t.rect.right for t in teclas_mapeadas)
        barra = pygame.Rect(x_ini, self.rect.top - 9, x_fim - x_ini, 4)
        pygame.draw.rect(superficie, (92, 173, 255), barra, border_radius=2)

    def desenhar(self, superficie: pygame.Surface) -> None:
        """Desenha a moldura do piano de 88 teclas, feltro vermelho, teclas brancas e pretas."""
        moldura = pygame.Rect(
            self.rect.left - 10,
            self.rect.top - 16,
            self.rect.width + 20,
            self.rect.height + 26,
        )
        pygame.draw.rect(superficie, (18, 21, 28), moldura, border_radius=12)
        pygame.draw.rect(superficie, (55, 62, 78), moldura, width=2, border_radius=12)

        # Indicador visual da região atualmente vinculada ao teclado do computador
        self._desenhar_indicador_faixa_pc(superficie)

        for tecla in self.teclas_brancas:
            tecla.desenhar(superficie, self.fonte_nota, self.fonte_atalho)

        for tecla in self.teclas_pretas:
            tecla.desenhar(superficie, self.fonte_nota, self.fonte_atalho)

        # Faixa de feltro carmesim tradicional no topo das teclas
        feltro = pygame.Rect(self.rect.left, self.rect.top, self.rect.width, 3)
        pygame.draw.rect(superficie, (148, 28, 36), feltro)
