"""Leitura de partituras (MusicXML, MIDI e PDF via OMR) e extração de NotaEvento."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from src.nota_evento import NotaEvento

try:
    import music21  # type: ignore[import-untyped]
except ImportError:  # pragma: no cover - fallback amigável
    music21 = None

try:
    import pymupdf as fitz  # PyMuPDF  # type: ignore[import-untyped]
except ImportError:  # pragma: no cover - compatibilidade com versões antigas
    try:
        import fitz  # type: ignore[import-untyped]
    except ImportError:
        fitz = None


class LeitorPartitura:
    """Converte PDF (OMR com PyMuPDF + Audiveris) e extrai lista de NotaEvento."""

    EXTENSOES_MUSICXML = {".xml", ".musicxml", ".mxl"}
    EXTENSOES_MIDI = {".mid", ".midi"}
    EXTENSOES_PDF = {".pdf"}
    EXTENSOES_SUPORTADAS = EXTENSOES_MUSICXML | EXTENSOES_MIDI | EXTENSOES_PDF

    def __init__(self, caminho_audiveris: str | None = None, bpm_padrao: float = 120.0) -> None:
        self.caminho_audiveris = caminho_audiveris or os.environ.get("AUDIVERIS_PATH")
        self.bpm_padrao = bpm_padrao
        self.ultimo_aviso: str = ""

    def carregar(self, caminho_arquivo: str | Path) -> list[NotaEvento]:
        """Carrega uma partitura (MusicXML, MIDI ou PDF) e retorna os NotaEvento ordenados."""
        caminho = Path(caminho_arquivo)
        if not caminho.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")

        self.ultimo_aviso = ""
        extensao = caminho.suffix.lower()

        if extensao in self.EXTENSOES_PDF:
            return self._carregar_pdf(caminho)

        if extensao in self.EXTENSOES_MIDI:
            return self._carregar_com_music21(caminho)

        if extensao in self.EXTENSOES_MUSICXML:
            if music21 is not None:
                return self._carregar_com_music21(caminho)
            self.ultimo_aviso = "music21 não instalado; usando leitor MusicXML integrado."
            return self._carregar_musicxml_basico(caminho)

        raise ValueError(
            f"Formato não suportado ('{extensao}'). "
            "Use MusicXML (.musicxml, .xml, .mxl), MIDI (.mid, .midi) ou PDF (.pdf)."
        )

    def _carregar_com_music21(self, caminho: Path) -> list[NotaEvento]:
        """Usa music21 para extrair notas, acordes, tempo e durações reais em segundos."""
        if music21 is None:
            raise RuntimeError(
                "A biblioteca 'music21' é necessária para ler arquivos MIDI e MusicXML avançados. "
                "Instale com: pip install music21"
            )

        partitura = music21.converter.parse(str(caminho))
        eventos: list[NotaEvento] = []

        # Mapeia mudanças de andamento (BPM) ao longo da partitura
        mapa_tempos = self._extrair_mapa_tempos(partitura)

        # Processa cada parte separadamente para preservar vozes/mãos independentes
        partes = list(partitura.parts) if hasattr(partitura, "parts") and partitura.parts else [partitura]

        for parte in partes:
            plano = parte.flatten()
            for elemento in plano.notes:
                if elemento.tie is not None and elemento.tie.type in ("continue", "stop"):
                    continue

                offset_ql = float(elemento.offset)
                duracao_ql = float(elemento.duration.quarterLength)
                if duracao_ql <= 0:
                    continue

                inicio_seg = self._quarter_para_segundos(offset_ql, mapa_tempos)
                fim_seg = self._quarter_para_segundos(offset_ql + duracao_ql, mapa_tempos)
                duracao_seg = max(0.06, fim_seg - inicio_seg)

                velocidade = 0.8
                if hasattr(elemento, "volume") and elemento.volume and elemento.volume.velocityScalar:
                    velocidade = float(elemento.volume.velocityScalar)

                if isinstance(elemento, music21.chord.Chord):
                    for pitch in elemento.pitches:
                        eventos.append(
                            NotaEvento(
                                nota=pitch.nameWithOctave,
                                inicio=inicio_seg,
                                duracao=duracao_seg,
                                intensidade=velocidade,
                            )
                        )
                elif isinstance(elemento, music21.note.Note):
                    eventos.append(
                        NotaEvento(
                            nota=elemento.pitch.nameWithOctave,
                            inicio=inicio_seg,
                            duracao=duracao_seg,
                            intensidade=velocidade,
                        )
                    )

        eventos.sort(key=lambda ev: (ev.inicio, ev.nota))
        if not eventos:
            raise ValueError("Nenhuma nota musical foi encontrada na partitura selecionada.")
        return eventos

    def _extrair_mapa_tempos(self, partitura: object) -> list[tuple[float, float]]:
        """Retorna lista ordenada de (offset_em_seminimas, bpm)."""
        marcas: list[tuple[float, float]] = []
        try:
            for offset_ini, _offset_fim, mm in partitura.metronomeMarkBoundaries():  # type: ignore[attr-defined]
                bpm = mm.getQuarterBPM() if mm is not None else None
                if bpm and bpm > 0:
                    marcas.append((float(offset_ini), float(bpm)))
        except Exception:
            pass

        if not marcas:
            return [(0.0, self.bpm_padrao)]

        marcas.sort(key=lambda item: item[0])
        if marcas[0][0] > 0.0:
            marcas.insert(0, (0.0, marcas[0][1]))
        return marcas

    @staticmethod
    def _quarter_para_segundos(offset_ql: float, mapa_tempos: list[tuple[float, float]]) -> float:
        """Converte uma posição em semínimas (quarterLength) para segundos acumulados."""
        tempo_seg = 0.0
        for idx, (inicio_trecho, bpm) in enumerate(mapa_tempos):
            if offset_ql <= inicio_trecho:
                break
            proximo_trecho = (
                mapa_tempos[idx + 1][0] if idx + 1 < len(mapa_tempos) else offset_ql
            )
            fim_trecho = min(offset_ql, proximo_trecho)
            if fim_trecho > inicio_trecho:
                tempo_seg += (fim_trecho - inicio_trecho) * (60.0 / bpm)
        return tempo_seg

    def _carregar_pdf(self, caminho_pdf: Path) -> list[NotaEvento]:
        """Valida o PDF com PyMuPDF (fitz) e executa Audiveris (OMR) para gerar MusicXML."""
        # 1. Validação do PDF usando PyMuPDF (fitz)
        if fitz is not None:
            try:
                with fitz.open(str(caminho_pdf)) as doc:
                    if doc.page_count == 0:
                        raise ValueError("O arquivo PDF não contém páginas.")
            except Exception as exc:
                raise ValueError(f"Não foi possível abrir o PDF com PyMuPDF: {exc}") from exc

        # 2. Localiza o executável do Audiveris (OMR)
        executavel = self._encontrar_audiveris()
        if executavel is None:
            raise RuntimeError(
                "Para converter PDFs diretamente, instale o Audiveris (OMR) e adicione-o ao PATH "
                "ou defina a variável de ambiente AUDIVERIS_PATH. "
                "Alternativa rápida: use partituras em MusicXML (.musicxml/.mxl) ou MIDI (.mid)."
            )

        # 3. Executa o Audiveris em modo batch em um diretório temporário
        with tempfile.TemporaryDirectory(prefix="piano_omr_") as dir_temp:
            comando = [
                executavel,
                "-batch",
                "-export",
                "-output",
                dir_temp,
                str(caminho_pdf),
            ]
            try:
                resultado = subprocess.run(
                    comando,
                    capture_output=True,
                    text=True,
                    timeout=180,
                    check=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError("A conversão OMR do PDF excedeu o tempo limite (180 s).") from exc
            except OSError as exc:
                raise RuntimeError(f"Falha ao executar o Audiveris: {exc}") from exc

            arquivos_gerados = sorted(
                list(Path(dir_temp).rglob("*.mxl"))
                + list(Path(dir_temp).rglob("*.musicxml"))
                + list(Path(dir_temp).rglob("*.xml"))
            )
            if not arquivos_gerados:
                detalhe = (resultado.stderr or resultado.stdout or "").strip()
                resumo = f" Detalhe: {detalhe[:160]}" if detalhe else ""
                raise RuntimeError(
                    "O Audiveris não conseguiu extrair MusicXML deste PDF." + resumo
                )

            eventos = self.carregar(arquivos_gerados[0])
            self.ultimo_aviso = f"PDF convertido via Audiveris ({arquivos_gerados[0].name})."
            return eventos

    def _encontrar_audiveris(self) -> str | None:
        """Procura o binário do Audiveris no caminho informado, no PATH ou em pastas padrão."""
        if self.caminho_audiveris and Path(self.caminho_audiveris).exists():
            return self.caminho_audiveris

        for nome in ("audiveris", "Audiveris", "Audiveris.bat", "Audiveris.exe"):
            encontrado = shutil.which(nome)
            if encontrado:
                return encontrado

        candidatos_windows = (
            Path(r"C:\Program Files\Audiveris\bin\Audiveris.bat"),
            Path(r"C:\Program Files\Audiveris\Audiveris.exe"),
            Path(r"C:\Program Files (x86)\Audiveris\bin\Audiveris.bat"),
        )
        for candidato in candidatos_windows:
            if candidato.exists():
                return str(candidato)

        return None

    def _carregar_musicxml_basico(self, caminho: Path) -> list[NotaEvento]:
        """Leitor MusicXML leve em Python puro (fallback quando music21 não está instalado)."""
        raiz = self._ler_raiz_musicxml(caminho)
        eventos: list[NotaEvento] = []

        for parte in raiz.findall("part"):
            divisions = 1.0
            bpm = self.bpm_padrao
            tempo_atual_seg = 0.0
            inicio_ultima_nota_seg = 0.0

            for compasso in parte.findall("measure"):
                for elem in compasso:
                    tag = elem.tag.split("}")[-1]

                    if tag == "attributes":
                        div_el = elem.find("divisions")
                        if div_el is not None and div_el.text:
                            divisions = max(1.0, float(div_el.text))

                    elif tag == "direction":
                        sound_el = elem.find("sound")
                        if sound_el is not None and sound_el.attrib.get("tempo"):
                            bpm = max(20.0, float(sound_el.attrib["tempo"]))

                    elif tag == "sound" and elem.attrib.get("tempo"):
                        bpm = max(20.0, float(elem.attrib["tempo"]))

                    elif tag == "backup":
                        dur_el = elem.find("duration")
                        if dur_el is not None and dur_el.text:
                            tempo_atual_seg = max(
                                0.0,
                                tempo_atual_seg - (float(dur_el.text) / divisions) * (60.0 / bpm),
                            )

                    elif tag == "forward":
                        dur_el = elem.find("duration")
                        if dur_el is not None and dur_el.text:
                            tempo_atual_seg += (float(dur_el.text) / divisions) * (60.0 / bpm)

                    elif tag == "note":
                        eh_acorde = elem.find("chord") is not None
                        eh_pausa = elem.find("rest") is not None
                        dur_el = elem.find("duration")
                        dur_div = float(dur_el.text) if (dur_el is not None and dur_el.text) else divisions
                        dur_seg = max(0.06, (dur_div / divisions) * (60.0 / bpm))

                        inicio_nota = inicio_ultima_nota_seg if eh_acorde else tempo_atual_seg

                        if not eh_pausa:
                            pitch_el = elem.find("pitch")
                            if pitch_el is not None:
                                step = (pitch_el.findtext("step") or "C").strip()
                                alter = int(float(pitch_el.findtext("alter") or 0))
                                octave = int((pitch_el.findtext("octave") or "4").strip())
                                acidente = "#" * alter if alter > 0 else "b" * (-alter)
                                eventos.append(
                                    NotaEvento(
                                        nota=f"{step}{acidente}{octave}",
                                        inicio=inicio_nota,
                                        duracao=dur_seg,
                                    )
                                )

                        if not eh_acorde:
                            inicio_ultima_nota_seg = tempo_atual_seg
                            tempo_atual_seg += dur_seg

        eventos.sort(key=lambda ev: (ev.inicio, ev.nota))
        if not eventos:
            raise ValueError("Nenhuma nota encontrada no arquivo MusicXML.")
        return eventos

    @staticmethod
    def _ler_raiz_musicxml(caminho: Path) -> ET.Element:
        """Lê a árvore XML de um arquivo .musicxml/.xml ou compactado .mxl."""
        if caminho.suffix.lower() == ".mxl":
            with zipfile.ZipFile(caminho, "r") as zf:
                nomes_xml = [
                    n for n in zf.namelist()
                    if n.lower().endswith((".xml", ".musicxml")) and not n.startswith("META-INF")
                ]
                if not nomes_xml:
                    raise ValueError("Arquivo .mxl inválido: nenhum XML de partitura encontrado.")
                return ET.fromstring(zf.read(nomes_xml[0]))
        return ET.parse(caminho).getroot()
