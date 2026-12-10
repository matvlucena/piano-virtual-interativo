# Roteiro de Apresentação — Piano Virtual Interativo (Máx. 2 minutos)

Tempo alvo: **~1 min 45 s** (cerca de 255 palavras, deixando margem de segurança dentro dos 2 minutos).

---

### Slide 1 — Capa e Problema *(0:00 – 0:15 | 15s)*
> "Olá! Meu projeto é um **Piano Virtual Interativo em Python**. Como partituras em PDF são estáticas e exigem leitura musical prévia, criei um piano 2D de **88 teclas** que gera som em tempo real e ilumina as teclas conforme a música toca."

### Slide 2 — Ferramentas e Bibliotecas *(0:15 – 0:35 | 20s)*
> "Desenvolvido em Python no VS Code com ambiente virtual, o projeto usa **Pygame** para a interface a 60 FPS e controle de eventos, **NumPy** para sintetizar as notas sem arquivos de áudio externos, **music21** para ler MusicXML e MIDI, e **PyMuPDF com Audiveris** para suporte opcional a PDFs."

### Slide 3 — Arquitetura Orientada a Objetos *(0:35 – 1:00 | 25s)*
> "O código segue Programação Orientada a Objetos, com cada classe em seu módulo dentro de `src`. No fluxo principal, o `LeitorPartitura` converte a partitura em objetos `NotaEvento`; o `Reprodutor` percorre esses eventos no tempo, acionando o `GeradorSom` no áudio e o `Teclado` no visual — tudo integrado pela classe `App`."

### Slide 4 — Síntese Sonora e 88 Teclas *(1:00 – 1:25 | 25s)*
> "No `GeradorSom`, cada nota tem sua frequência calculada pelo temperamento igual e sintetizada somando fundamental, harmônicos e decaimento suave, sem estalos. Já o `Teclado` gera exatamente as **52 teclas brancas e 36 pretas** de `A0` a `C8`, tocáveis por mouse e por uma faixa móvel de 3 oitavas no teclado do PC."

### Slide 5 — Evolução do Desenvolvimento *(1:25 – 1:45 | 20s)*
> "O projeto evoluiu em quatro etapas: planejamento das classes, protótipo inicial de 3 oitavas com exemplos do IMSLP, ajuste das dependências para Python 3.14 com `pygame-ce`, e expansão para as 88 teclas com Play, Pausa, velocidade e barra de progresso clicável."

### Slide 6 — Conclusão *(1:45 – 1:55 | 10s)*
> "O resultado é um app desktop leve, 100% em Python, modular e pronto para rodar com `python main.py` ou `F5` no VS Code. Obrigado!"
