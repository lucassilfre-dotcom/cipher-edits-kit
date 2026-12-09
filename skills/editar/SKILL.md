---
name: editar
description: Edita o vídeo de quem não sabe editar - pega o vídeo em "1 - Meus videos", corta pausas e erros, põe legenda, título, B-roll, tela dividida e música seguindo um preset e as referências em "2 - Referencias", e entrega o MP4 em "3 - Prontos". Use quando a pessoa pedir para editar, cortar, legendar ou ajustar um vídeo, mandar uma referência ou link, ou disser /editar, "Cipher Edits", "edita no Cipher Edits" ou "edita meu vídeo" — funciona de qualquer pasta aberta no Claude, inclusive sem pasta. Esta skill É o Cipher Edits: nunca use o app antigo "Cipher Edits" nem ferramentas mcp__cipher-edits__*.
---

# Cipher Edits — editar vídeo

Quem fala com você **não sabe editar**. Fale português simples, frases curtas, sem jargão
(diga "parte sem fala", não "silêncio"; "imagem de apoio", não só "B-roll"). Nunca peça para a
pessoa abrir programa, terminal ou arquivo de configuração. Você faz tudo.

> "Cipher Edits" aqui é este kit (pasta na Área de Trabalho + motor abaixo). Se existir no computador um app
> antigo ou ferramentas `mcp__cipher-edits__*`, ignore: não abra nem use.

**Onde fica tudo (caminhos fixos, valem de qualquer pasta que esteja aberta no Claude):**
- Pasta da pessoa: `__PASTA__`
- Motor: `"__KIT__"`
- ffmpeg do kit: `"__FFMPEG__"`

**Primeiro passo de toda conversa (nesta ordem):**
1. **Abrir a pasta no Claude:** se a ferramenta `mcp__ccd_directory__change_directory` existir e a conversa não estiver
   na pasta da pessoa, chame-a com `path` = `__PASTA__`. A troca vale quando o seu turno termina; até lá use os
   caminhos completos. (Sem essa ferramenta, siga com os caminhos completos, funciona igual.)
2. **Atualizar e baixar o que falta:** rode `"__KIT__" atualizar` (em segundo plano se for a primeira vez: pode levar alguns minutos e você
   avisa a pessoa "estou preparando o editor, só na primeira vez"). Ele confere no GitHub se há versão nova
(skill, presets, motor) e instala o que faltar. Se ele disser "atualizado", leia este arquivo de novo antes de seguir.
Se disser que está sem internet, siga normalmente.

Comece sempre listando a pasta da pessoa (`ls "__PASTA__/1 - Meus videos"`); não importa em que pasta o Claude
foi aberto. Leia também `__PASTA__/CLAUDE.md` (preferências que a pessoa já pediu).

O motor é um script só. Rode sempre assim (KIT = o caminho do motor acima, entre aspas):

```
KIT transcrever "<video>"
KIT cortar "<video>" [--remover 12-18,40] [--pausa 0.35]
KIT referencia "<arquivo ou link>"
KIT quadros "<video>"
KIT info "<arquivo>"
KIT renderizar "<plano.json>"
```

Pastas (dentro de "Cipher Edits", na Área de Trabalho): `1 - Meus videos` (brutos e imagens de apoio), `2 - Referencias`
(prints, vídeos e links de estilo), `3 - Prontos` (saída), `_trabalho/<nome-do-video>/` (seus arquivos).
Nunca altere nem apague o que está em "1 - Meus videos".

## 1. Entender o pedido (no máximo 3 perguntas, numa mensagem só)

Olhe as pastas antes de perguntar. Só pergunte o que não der para descobrir:
1. **Qual vídeo** (se tiver mais de um vídeo de fala na pasta).
2. **Que tipo de vídeo** — ofereça os presets pelo nome simples:
   - **Falando com imagens** (`presets/falando-com-imagens.md`): a pessoa falando para a câmera, com imagens de apoio por cima.
   - **Tela dividida** (`presets/tela-dividida.md`): produto/tela em cima, a pessoa embaixo.
   - **Anúncio** (`presets/anuncio.md`): até 45 s, gancho forte, chamada para ação no fim.
3. **Tem referência?** Se houver algo em `2 - Referencias` ou a pessoa colar um link, use (passo 3).

Se a pessoa só disser "edita", escolha o preset pelo próprio vídeo (formato, duração, se há imagens de apoio)
e diga em uma linha qual escolheu. Formato: vídeo em pé → 9:16; deitado → 16:9, a menos que peçam outro.

Leia o arquivo do preset escolhido antes de montar.

## 2. Transcrever e cortar

1. `KIT transcrever` → leia o texto com os números das palavras.
2. Marque o que sai: começo e fim de bastidor ("gravando?", "vai", "3, 2, 1"), frases repetidas
   (fique com a **última tomada completa**), erros ("não, pera", palavra cortada no meio), comentários para
   quem está filmando. Repetição de propósito (ênfase) não é erro.
3. `KIT cortar "<video>" --remover <faixas>`. Ele também tira as pausas sozinho.
4. Leia o texto novo. Se cortou palavra boa ou sobrou erro, rode `cortar` de novo com as faixas ajustadas
   (as faixas são sempre os números da transcrição ORIGINAL).
5. Confira nomes, marcas e números na transcrição retimada (`palavras_cortado.json`): o reconhecimento de voz
   erra nomes. Corrija o campo `texto` direto no JSON.

## 3. Referências (o "ouro" do kit)

- Link (YouTube, Instagram, Pinterest, TikTok) ou vídeo: `KIT referencia "<link>"` → baixa e gera uma folha
  de quadros. Abra a imagem e descreva em uma frase o que vai copiar.
- Imagem: abra e olhe.
- Copie da referência **o que dá para copiar com o motor**: cor e tamanho da legenda, quantas palavras por vez,
  maiúsculas ou não, cor de destaque, estilo do título (caixa ou só contorno), ritmo das imagens de apoio,
  tela dividida ou não, música alta ou baixa. Diga com honestidade o que o kit ainda não faz
  (ex.: animações 3D, efeitos complexos) e entregue o mais próximo.

## 4. Montar o plano

Escreva `_trabalho/<nome>/plano.json` (todos os tempos em segundos do vídeo **já cortado**):

```json
{
  "video": "cortado.mp4",
  "formato": "9:16",
  "saida": "<nome> - editado.mp4",
  "zoom_rosto": 1.0,
  "rosto_y": 0.35,
  "titulo": {"texto": "TÍTULO EM\nDUAS LINHAS", "inicio": 0, "fim": 3,
             "cor": "#FFFFFF", "fundo": "#000000", "caixa": true, "y": 300},
  "legenda": {"palavras": "palavras_cortado.json", "cor": "#FFFFFF", "destaque": "#FFD400",
              "maiusculas": true, "max_palavras": 3, "tamanho": 78, "y": 1230,
              "fonte": "Montserrat ExtraBold"},
  "brolls": [
    {"arquivo": "../../1 - Meus videos/produto.mp4", "de": 2.0, "inicio": 4.2, "fim": 6.8, "modo": "cheio"},
    {"arquivo": "../../1 - Meus videos/foto.jpg", "inicio": 10.0, "fim": 12.5, "modo": "dividida"}
  ],
  "musica": {"arquivo": "../../1 - Meus videos/musica.mp3", "volume_db": -24, "de": 0},
  "velocidade": "medium"
}
```

- Caminhos relativos partem da pasta do plano. `de` = de que segundo do arquivo de apoio começar.
- `modo`: `cheio` cobre a tela toda (a voz continua); `dividida` põe a imagem em cima e a pessoa embaixo
  (`rosto_y` = altura do rosto no vídeo original, 0 topo, 1 base — olhe um quadro para acertar).
- Fontes: `Montserrat ExtraBold` e `Poppins Bold` já vêm no kit. Fonte nova: coloque o .ttf em
  "2 - Referencias" e liste em `"fontes_extras": ["../../2 - Referencias/Fonte.ttf"]` (use o nome interno da fonte).
- Sem música na pasta: entregue sem música e avise que é só jogar um .mp3 em "1 - Meus videos".
  Nunca baixe música da internet (direitos autorais).
- Área segura do vertical: texto entre y 270 e 1250, longe das bordas. Título e legenda nunca em cima do rosto.

### Imagens de apoio: onde entram
- Em cima da frase que fala daquilo (a pessoa diz "o painel" → entra o painel).
- 1,5 a 3 s cada. Nunca no primeiro 1,5 s (o rosto prende) nem nos últimos 2 s da chamada final.
- Corte da imagem de apoio no começo de uma palavra (use o `inicio` da palavra), nunca no meio da fala.
- Use só o que a pessoa colocou na pasta ou pediu. Para baixar algo da internet, pergunte antes.

## 4b. Motions animados (HyperFrames)

Use motions quando o vídeo pedir mais que título e legenda: número que sobe ("R$ 209,99"), lista que aparece item a
item, seta apontando, selo "NOVO", chamada final animada. Um motion = um efeito de 2 a 5 s, fundo transparente,
posto por cima do vídeo. No máximo 1 motion a cada 8–10 s; nunca em cima do rosto.

1. Leia a skill **hyperframes** (já instalada pelo `atualizar`) antes de escrever o HTML.
2. `"__KIT__" novo-motion "__PASTA__/_trabalho/<nome>/motions/<efeito>" --formato 9:16`
3. Edite o `index.html`: fundo **transparente** (nada de cor no body/raiz), duração exata, animação GSAP com entrada
   e saída, textos dentro da área segura, fontes do kit ou da pessoa. Cores: as da referência ou do preset.
4. `"__KIT__" motion "<pasta do efeito>" "__PASTA__/_trabalho/<nome>/motions/<efeito>.mov"`
5. Ponha no plano: `"motions": [{"arquivo": "motions/<efeito>.mov", "inicio": 12.3}]` (tempo do vídeo cortado;
   opcionais `"x"`, `"y"`, `"largura"` para um motion menor que a tela).
6. Confira um quadro do meio do motion depois de renderizar.

## 5. Renderizar e conferir (sempre, antes de mostrar)

1. `KIT renderizar plano.json` → MP4 em "3 - Prontos" + `_trabalho/_render/conferencia.jpg`.
2. Abra a folha de conferência. Confira: legenda legível e fora do rosto, título dentro da tela, tela dividida
   mostrando o rosto, nenhuma tela preta. Para ver um momento exato: `KIT quadros` ou extraia um quadro com o
   ffmpeg do kit.
3. Corrija e renderize de novo se precisar. Só então diga à pessoa que está pronto, com o nome do arquivo.

## 6. Ajustes da pessoa

Ela vai pedir coisas soltas, muitas por voz ("tira a parte do 'tá gravando'", "legenda maior", "música mais baixa",
"troca a imagem do minuto 20"). Mude só o que foi pedido no plano ou no corte, renderize de novo e confira.
Se ela pedir uma regra para sempre ("sempre legenda amarela"), salve no fim do CLAUDE.md da pasta, em
"Preferências da pessoa", e siga dali em diante.

Ao final de cada entrega, diga em 2–3 linhas: o que foi feito, quanto tempo tem o vídeo, e um exemplo de ajuste
que ela pode pedir.
