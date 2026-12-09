# Estilos visuais

Cada estilo é um arquivo `.json` com cores, fontes, legenda, título e cor do vídeo. O motor usa o mesmo estilo
nos motions (`KIT criar-motion TIPO ESTILO ...`) e você copia `legenda`, `titulo` e `cor` para o plano.

| Estilo | Para quê |
|---|---|
| **clean** | branco e amarelo, limpo, caixas brancas arredondadas — combina com quase tudo (padrão) |
| **impacto** | preto e vermelho, letras inclinadas, forte — vendas, ofertas, carros |
| **neon** | verde-limão sobre escuro, moderno — tecnologia, dicas, público jovem |
| **corporativo** | azul e branco, sóbrio, caixas retas, legenda em caixa — empresas, serviços, mentorias |

Prévia de cada estilo: `previas/<estilo>.jpg`.

## Tipos de motion (`KIT criar-motion TIPO ESTILO SAIDA.mov --dados '{...}' --dur 3`)

| Tipo | Dados | Quando |
|---|---|---|
| `gancho` | `linha1` (pequena, opcional), `linha2` (grande) | título/gancho dos primeiros segundos |
| `numero` | `numero` ("R$ 209.990", "+300", "92%"), `rotulo` | preço, número, resultado (o número conta subindo) |
| `lista` | `titulo` (opcional), `itens` (2 a 4) | itens falados em sequência, entram um a um |
| `cta` | `texto`, `botao` | chamada final ("Clique no link", "Siga o perfil") |
| `selo` | `texto` | etiqueta curta ("NOVO", "OFERTA", "GRÁTIS") |

Em qualquer texto, `*palavra*` sai na cor de destaque. Posição: `--dados` aceita `"y": 1250` (px do topo, padrão 420).
Use `--dur` igual à duração da frase que o motion ilustra.

Para criar um estilo novo a partir de uma referência: copie um `.json`, troque as cores/fontes e salve com outro nome.
