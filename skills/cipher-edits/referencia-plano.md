# Plano (`_trabalho/<nome>/plano.json`) — todos os campos

Tempos em segundos do vídeo JÁ CORTADO. Caminhos relativos partem da pasta do plano.
Os comentários `//` acima são só explicação: não vão no arquivo.

```json
{
  "video": "cortado.mp4",
  "formato": "9:16",                    // 9:16 | 16:9 | 1:1 | 4:5
  "saida": "<nome> - editado.mp4",
  "rosto_y": 0.35,                      // centro do rosto (0 topo, 1 base) — KIT rosto
  "cor": {"contraste": 1.04, "saturacao": 1.08, "brilho": 0.0},   // copie do estilo
  "limpar_voz": false,                  // true tira chiado leve
  "zooms": [{"inicio": 8.2, "fim": 11.0, "escala": 1.2}],
  "brolls": [
    {"arquivo": "../../1 - Meus videos/produto.mp4", "de": 2.0, "inicio": 4.2, "fim": 6.8, "modo": "cheio"},
    {"arquivo": "../../1 - Meus videos/foto.jpg", "inicio": 10.0, "fim": 12.5, "modo": "dividida"}
  ],
  "motions": [{"arquivo": "motions/abertura.mov", "inicio": 0.0, "modo": "dividida"}],   // modo só no estilo caderno
  "legenda": {"palavras": "palavras_cortado.json",          // + os campos "legenda" do estilo
              "ocultar": [[0.0, 2.6]], "y": 1230, "y_dividida": 960, "caixa": false},
  "titulo": {"texto": "", "inicio": 0, "fim": 3},           // título simples sem motion (opcional)
  "titulo_final": {"texto": "", "inicio": 0, "fim": 0},
  "musica": {"arquivo": "../../1 - Meus videos/musica.mp3", "volume_db": -24,
             "virada_no_arquivo": 12.5, "virada_no_video": 2.6, "abaixar_sob_voz": true, "fade_saida": 1.5},
  "fontes_extras": [],
  "velocidade": "medium"
}
```

- `brolls[].modo`: `cheio` (tela toda, a voz continua) ou `dividida` (imagem em cima, pessoa embaixo).
- `de` = segundo do arquivo de apoio onde começar (trecho estável).
- Legenda é quebrada sozinha nas bordas de `brolls` e `zooms`; escolha essas bordas no `inicio` de palavras.
- `ocultar`: trechos em que um motion já mostra a frase.
- `motions[].modo: "dividida"`: a pessoa desce para a metade de baixo enquanto o motion está na tela (estilo caderno).
- `legenda`: além dos campos do estilo, aceita `negrito`, `minusculas`, `espacamento`, `desfoque`, `sombra_alfa`.
- `motions[].x/y/largura`: para um motion menor que a tela (o padrão é a tela inteira, transparente).
