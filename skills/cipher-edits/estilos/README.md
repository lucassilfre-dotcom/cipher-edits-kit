# Estilos visuais

Cada estilo foi recriado a partir de um Reel real que está performando (dez/2026), estudado quadro a quadro:
cor, fontes, posição e tamanho da legenda, tipo de motion, entradas e ritmo. Não é só trocar cor e fonte:
cada um tem o próprio template de motions (`motions/<estilo>.html`), a própria legenda e as próprias regras de uso
(campo `regras` do JSON — siga todas).

| Estilo | Frase para a pessoa escolher | Referência estudada |
| --- | --- | --- |
| `caderno` | Tela dividida explicadora: papel de caderno em cima com recortes, medalha dourada, janelas de app e anotações à mão; você embaixo | Reels explicadores de IA/tech |
| `editorial` | Cara de cinema: cor quente e lavada, título gigante amarelo acima da cabeça, legenda pequena e elegante | Reels de educadores de edição |
| `tipografico` | Tipografia animada: telas brancas ou laranja com frases enormes, letra fina e grossa misturadas, carimbo | Reels de tipografia animada |
| `viral` | Títulos virais: cada frase vira um título, com uma palavra enorme amarela que entra quando é falada | Pacotes de títulos virais para CapCut/Premiere |

Prévias: `previas/<estilo>.jpg` (todos os motions do estilo sobre um fundo neutro). Mostre a prévia antes de a pessoa escolher.

## Papel de cada motion em cada estilo

Os modelos de vídeo falam em PAPÉIS (abertura, número, lista…). Use o tipo do estilo escolhido:

| Papel | caderno | editorial | tipografico | viral |
| --- | --- | --- | --- | --- |
| Abertura / título | `titulo` | `titulo` | `frase` | `titulo` |
| Começo de cada parte | `medalha` | `lista` (títulos que trocam) | `slot` | `largo` |
| Número / preço / resultado | `numero` | `numero` | `palavra` ou `frase` | `largo` |
| Lista de itens | `lista` | `lista` | `frase` (uma linha por item) | a própria legenda |
| Comparação | `antes_depois` | `titulo` com 2 linhas | `frase` com `~antes~` e `*depois*` | a própria legenda |
| Palavra-chave / destaque | `janela` (mostra o que foi feito) | `palavra` ou `tarja` | `carimbo` ou `palavra` | `legenda.chaves` |
| Chamada final | `titulo` ("Comenta X") | `titulo` + `sub` | `frase` laranja + `carimbo` | `titulo` |

Dados de cada tipo: campo `tipos` do JSON do estilo. `*palavra*` = destaque na cor do estilo.

## Como usar

```bash
KIT criar-motion titulo editorial _trabalho/<nome>/motions/abertura.mov --dados '{"texto":"Piloto|automático","sub":"adaptativo","barra":true}' --dur 4
```

No plano: `"motions": [{"arquivo": "motions/abertura.mov", "inicio": 0.0}]`.
- **caderno**: todo motion leva `"modo": "dividida"` (a pessoa desce para a metade de baixo enquanto o papel está em cima).
- **editorial** `palavra`/`tarja` e **tipografico** `frase`/`palavra`/`slot`: esconda a legenda nesse trecho (`legenda.ocultar`).
- **viral**: a legenda É o título (`legenda.modo: "viral"`); ponha em `legenda.chaves` a palavra que importa de cada frase.
- Copie `legenda` e `cor` do JSON do estilo para o plano (a skill faz isso sempre).

## Criar um estilo novo

1. Ache um Reel real do visual e estude quadro a quadro (`KIT quadros`).
2. Copie o template de motions mais parecido para `motions/<novo>.html` e mude o desenho.
3. Crie `estilos/<novo>.json` com `nome`, `frase`, `referencia`, `template`, `vars`, `legenda`, `cor`, `tipos`, `regras`.
4. Gere a prévia e teste num vídeo inteiro antes de oferecer.
