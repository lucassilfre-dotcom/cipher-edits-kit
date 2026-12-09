---
name: cipher-edits
description: Cipher Edits — edita vídeo para quem não sabe editar. Pega o vídeo em "1 - Meus videos" (pasta Cipher Edits da Área de Trabalho), corta pausas e erros, monta imagens de apoio, legenda, motions animados com fundo transparente e música no tempo certo, seguindo um MODELO de vídeo e um ESTILO visual, e entrega o MP4 em "3 - Prontos". Use quando a pessoa disser "Cipher Edits", "edita no Cipher Edits", "edita meu vídeo", /cipher-edits, pedir para cortar, legendar, ajustar um vídeo ou mandar uma referência — de qualquer pasta, inclusive sem pasta. Esta skill É o Cipher Edits; nunca use o app antigo "Cipher Edits" nem ferramentas mcp__cipher-edits__*.
---

# Cipher Edits — skill base de edição

Esta é a skill técnica: COMO se edita bem. Ela vale para todo vídeo. O que muda de um vídeo para outro vem de
dois presets que a pessoa escolhe:

- **Modelo** (`modelos/*.md`): o TIPO de vídeo — estrutura, ritmo, onde entram imagens de apoio e tela dividida.
- **Estilo** (`estilos/*.json` + `estilos/README.md`): o VISUAL — cores, fontes, legenda e o desenho dos motions.

Regra da casa: modelo e estilo decidem o gosto; esta skill decide a técnica. Se um preset contradiz uma regra
técnica daqui (ex.: legenda sobre o rosto), a técnica ganha.

Quem fala com você **não sabe editar**. Português simples, frases curtas, sem jargão ("parte sem fala", "imagem de
apoio", "animação"). Nunca peça para a pessoa abrir programa, terminal ou arquivo. Você faz tudo.

## 0. Onde fica tudo

- Pasta da pessoa: `__PASTA__` → `1 - Meus videos` (brutos, imagens de apoio, música), `2 - Referencias`,
  `3 - Prontos` (saída), `_trabalho/<nome-do-video>/` (seus arquivos). Nunca altere nem apague "1 - Meus videos".
- Motor: `"__KIT__"` (comandos abaixo). ffmpeg do kit: `"__FFMPEG__"`.
- Esta skill: a pasta deste arquivo (`modelos/`, `estilos/`, `motions/`).

**Primeiro passo de toda conversa, nesta ordem:**
1. Se a ferramenta `mcp__ccd_directory__change_directory` existir e a conversa não estiver na pasta da pessoa, chame-a
   com `path` = `__PASTA__` (vale quando seu turno termina; até lá use caminhos completos).
2. `"__KIT__" atualizar` — confere versão nova no GitHub e baixa o que faltar (na primeira vez demora alguns minutos:
   rode em segundo plano e avise "estou preparando o editor, só na primeira vez"). Se disser "atualizado", leia
   este arquivo de novo.
3. Leia `__PASTA__/CLAUDE.md` (preferências que a pessoa já pediu) e liste `1 - Meus videos`.

Comandos do motor (`KIT` = `"__KIT__"`):

| Comando | Faz |
|---|---|
| `KIT transcrever V` | transcrição palavra a palavra com números |
| `KIT cortar V --remover 12-18,40 [--pausa 0.3]` | tira pausas (medidas no áudio) e as palavras marcadas |
| `KIT musica ARQ` | mapa de energia da música: onde ela começa, a virada (drop) e o fim |
| `KIT referencia LINK_OU_ARQ` | baixa a referência e gera folha de quadros |
| `KIT rosto V` | onde está o rosto no quadro (para legenda, tela dividida e zoom) |
| `KIT criar-motion TIPO ESTILO SAIDA.mov --dados '{...}' [--dur 3]` | motion pronto do estilo, fundo transparente |
| `KIT novo-motion PASTA` + `KIT motion PASTA SAIDA.mov` | motion feito do zero em HyperFrames |
| `KIT renderizar PLANO.json` | vídeo final + folha de conferência |
| `KIT quadros V [--n 12]` / `KIT info ARQ` | conferência |

## 1. Entender o pedido (máximo 3 perguntas, numa mensagem só)

Olhe a pasta antes. Pergunte só o que não dá para descobrir, sempre com as opções na mão:
1. **Qual vídeo** (se houver mais de um de fala).
2. **Modelo** — diga os nomes de `modelos/` em uma linha cada. Se a pessoa não souber, escolha pelo material
   (tem imagens de apoio? é curto e vende algo? é vertical?) e diga qual escolheu.
3. **Estilo** — os nomes de `estilos/README.md`, com uma frase de cada. Mostre `estilos/previas/<estilo>.jpg`. Sem resposta: o do CLAUDE.md da pessoa, ou "editorial".

Quando houver referência (pasta 2 ou link), ela manda no estilo: copie dela o que der (passo 3).
Pergunte também, só se faltar: o **objetivo** (vender, ensinar, seguir o perfil) e a **chamada final** (CTA).
Nunca invente preço, oferta, número ou resultado.

## 2. Corte (a parte mais importante)

1. `KIT transcrever` e leia TUDO. Confira nomes, marcas e números (o reconhecimento erra) e corrija em
   `palavras.json` / `palavras_cortado.json` antes da legenda. Algarismos em números e preços ("R$ 209.990").
2. Marque para remover, pelos números da transcrição **original**:
   - bastidor: "gravando?", "vai", "3, 2, 1", "pode ir", "corta", conversa com quem filma;
   - retakes: a mesma frase dita duas vezes → fica a **última tomada completa e limpa**;
   - falsos começos, palavra cortada no meio, "não, pera";
   - muletas no começo da frase ("então", "pois é", "né", "tipo") quando há silêncio dos dois lados;
   - repetição de propósito (ênfase) **não** é erro.
3. `KIT cortar V --remover ...`. O padrão já tira toda pausa ≥ 0,3 s. Ritmo de referência: entre frases fica
   ~0,1–0,2 s; respiro natural depois de vírgula até 0,3 s. Nunca acelere a voz.
4. **Corte entre frases, nunca no meio de uma.** Uma muleta grudada na palavra seguinte fica (cortar come a palavra).
5. Releia o texto cortado inteiro: toda frase inteira, nenhum retake sobrando, nenhuma voz de bastidor, começo na
   voz firme da pessoa (nada de "é..." abrindo o vídeo). O vídeo começa na primeira palavra e termina logo depois
   da última.
6. Ajuste fino: se uma palavra boa sumiu, rode `cortar` de novo sem ela na lista.

## 3. Referências (o "ouro")

`KIT referencia <link ou arquivo>` → abra a folha de quadros. Escreva em 3 linhas o que vai copiar: cor e tamanho
da legenda, palavras por vez, caixa alta ou não, cor de destaque, como entram os títulos, ritmo das imagens de apoio,
tela dividida, música alta ou baixa. Ajuste o estilo no plano (cores, fontes) para chegar perto. Diga com honestidade
o que o kit ainda não faz e entregue o mais próximo.

## 4. Montagem (plano)

Escreva `_trabalho/<nome>/plano.json` com os tempos do vídeo **já cortado** (`palavras_cortado.json`).
Campos completos em `referencia-plano.md` (ao lado deste arquivo).

### Imagens de apoio (B-roll)
- Casa com a fala **ao pé da letra**: a pessoa fala do painel → aparece o painel. Recurso citado = recurso funcionando.
- Use o **trecho estável** do clipe (sem o tranco do começo/fim da câmera). `KIT quadros` ajuda a escolher.
- **Bordas presas à fala:** começa e termina no **início de uma palavra** (use o `inicio` da palavra); na troca de
  frase, junto do corte. Nunca no meio de uma palavra.
- Duração 1,5–3 s (lista de itens: 0,6–1 s por item, uma imagem por item). Não repita a mesma cena no vídeo.
- Primeiro 1,5 s: o rosto prende — imagem de apoio só se o modelo pedir tela dividida no gancho.
- A pessoa não some por mais de ~4 s seguidos, salvo no modelo "narração".
- Clipe horizontal em vídeo vertical: preencha com corte (padrão) ou use tela dividida; nunca tarja preta.
- Use só o que a pessoa pôs na pasta ou pediu. Baixar algo da internet: pergunte antes.

### Legenda (regras fixas)
- **Legenda corta junto com a imagem de apoio, tolerância zero:** o motor quebra a legenda nas bordas de cada imagem
  de apoio e de cada zoom; você garante que essas bordas caiam em início de palavra.
- 2–3 palavras por vez, quebradas em fim de frase (frases diferentes nunca dividem a mesma legenda). Pergunta mantém "?".
- Texto = o que a pessoa fala, em português correto.
- **Nunca sobre o rosto, a boca ou o queixo**, nem sobre produto, logo ou placa. Altura padrão: na altura do peito
  (`y` ≈ 1230 de 1920). Use `KIT rosto` e confira quadros.
- Em tela dividida a legenda vai na emenda.
- Fundo claro atrás: ligue a caixa escura (`"caixa": true`). Um visual só para o vídeo todo.
- Enquanto um motion mostra uma frase, a legenda daquele trecho sai (`"legenda": {"ocultar": [[ini, fim]]}`).

### Zoom no rosto (punch-in)
Quando só a pessoa está na tela por mais de ~4 s, varie com corte seco em zoom (1,15–1,25) nas frases de impacto
(números, promessa, virada, CTA): `"zooms": [{"inicio", "fim", "escala": 1.2}]`, sempre de borda de frase a borda
de frase. Nunca dois zooms seguidos iguais; alterne 1,0 ↔ 1,2.

### Motions (animações com fundo transparente)
- Um motion = uma ideia de 2–5 s: abertura, número ou preço, lista de itens, comparação, destaque, chamada final.
  O tipo certo de cada papel em cada estilo está na tabela de `estilos/README.md`; siga também as `regras` do JSON do estilo.
- Primeiro tente `KIT criar-motion` com o estilo escolhido (tipos em `estilos/README.md`). Do zero, só quando nenhum
  tipo servir: leia a skill **hyperframes**, `KIT novo-motion`, desenhe com as cores/fontes do estilo, `KIT motion`.
- Entra no **início da frase** que ele ilustra e sai no fim dela (ou no próximo corte). Motion de número fica até o
  fim da frase. Mostra o que a fala diz, com as palavras agrupadas como a fala agrupa.
- Nunca sobre rosto, produto, logo; nunca no mesmo lugar da legenda ao mesmo tempo.
- Escalonado (itens entram um depois do outro, 2–5 quadros) e saída na mesma direção da próxima entrada.
- Sem traço/linha decorativa riscando embaixo do texto ("cara de IA"), sem faixa colorida presa dentro do motion.
- No máximo 1 motion a cada 6–8 s; o gancho e o CTA quase sempre têm um.
- Texto longo de CTA aparece inteiro em ~1 s e fica parado ≥ 3 s para leitura.

### Música
- Toda música tem começo, virada e fim. `KIT musica ARQ` mostra a energia e sugere a virada.
- **A virada entra quando o conteúdo começa** (logo depois do gancho/título): `"virada_no_arquivo"` (s da música) e
  `"virada_no_video"` (s do vídeo). O motor encaixa e faz o fim junto com o fim do vídeo (fade 1,5 s).
- Volume: a voz manda. Padrão −24 dB com abaixamento automático sob a fala (`"abaixar_sob_voz": true`).
- Conversa, depoimento emocionado ou bate-papo: sem música (ou só no começo e no fim).
- Nunca baixe música da internet (direito autoral). Sem música na pasta: entregue sem e avise que é só jogar um .mp3.

### Voz e cor
- Voz: o motor nivela em −14 LUFS e limita picos; `"limpar_voz": true` tira chiado leve (ruído de rua/ventilador).
- Cor: correção suave por padrão do estilo (`"cor"`), nunca filtro pesado.

## 5. Renderizar e conferir (sempre, antes de mostrar)

1. `KIT renderizar plano.json` → MP4 em "3 - Prontos" + `_trabalho/_render/conferencia.jpg`.
2. Abra a folha e quadros nos pontos críticos (`ffmpeg -ss T`): primeiro segundo, cada motion no meio, cada borda
   de imagem de apoio, o CTA. Lista:
   - nada sobre rosto/boca, produto, logo; legenda legível; nada vazando da tela (texto entre x 65–1015, y 270–1250);
   - legenda trocando exatamente no corte; nenhuma tela preta, quadro congelado ou tarja;
   - motion aparece transparente (sem caixa preta em volta);
   - música entrando na virada e acabando com o vídeo; voz clara.
3. Corrija e renderize de novo. Só então diga que está pronto, com o nome do arquivo e a duração.

## 6. Ajustes e melhoria contínua

A pessoa pede ajustes soltos, muitas vezes por voz. Mude só o que foi pedido (plano ou corte), renderize e confira.
**Toda correção que vale para os próximos vídeos vira regra no fim de `__PASTA__/CLAUDE.md`** ("Preferências da
pessoa"), no mesmo turno, sem ela pedir — e diga em uma linha que guardou. Preferência dela vence o preset.

Ao entregar: 2–3 linhas com o que foi feito, a duração e um exemplo de ajuste que ela pode pedir.
