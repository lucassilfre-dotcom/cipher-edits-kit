#!/bin/bash
# Instalador do Kit Edição com IA (Mac). Pode rodar de novo: continua de onde parou.
set -u
PACOTE="$(cd "$(dirname "$0")/.." && pwd)"
KIT="$HOME/.cipher-edits"
PASTA="${KIT_EDICAO_PASTA:-$HOME/Desktop/Cipher Edits}"  # na Área de Trabalho, para achar rápido
mkdir -p "$HOME/Desktop"
LOG="$HOME/cipher-edits-instalacao.log"
MODELO_URL="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin"

passo() { echo ""; echo "==> $1"; echo "$(date '+%H:%M:%S') $1" >> "$LOG"; }
falha() { echo ""; echo "ERRO: $1"; echo "Detalhes em: $LOG"; echo "ERRO: $1" >> "$LOG"; exit 1; }
baixa() { curl -fL --retry 3 --progress-bar -o "$2" "$1" 2>>"$LOG" || falha "não consegui baixar $1 (confira a internet)"; }

echo "Cipher Edits — instalação" | tee "$LOG"
echo "Leva de 5 a 15 minutos. Deixe o computador ligado na tomada."

passo "1/6 Conferindo o computador"
case "$(uname -m)" in
  arm64) PLAT=osx-arm64 ;;
  x86_64) PLAT=osx-64 ;;
  *) falha "processador não suportado: $(uname -m)" ;;
esac
curl -fsS --max-time 15 -o /dev/null https://github.com || falha "sem internet"
LIVRE=$(df -g "$HOME" | awk 'NR==2{print $4}')
[ "${LIVRE:-0}" -ge 3 ] || falha "precisa de pelo menos 3 GB livres (tem ${LIVRE} GB)"
mkdir -p "$KIT/modelos"

passo "2/6 Baixando o gerenciador de programas"
if [ ! -x "$KIT/micromamba" ]; then
  baixa "https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-$PLAT" "$KIT/micromamba"
  chmod +x "$KIT/micromamba"
  xattr -d com.apple.quarantine "$KIT/micromamba" 2>/dev/null || true
fi

passo "3/6 Instalando ffmpeg, reconhecimento de voz e Python (a parte mais demorada)"
if [ ! -x "$KIT/env/bin/whisper-cli" ] || [ ! -x "$KIT/env/bin/ffmpeg" ]; then
  MAMBA_ROOT_PREFIX="$KIT/mamba" "$KIT/micromamba" create -y -p "$KIT/env" -c conda-forge \
    python=3.12 ffmpeg whisper.cpp yt-dlp >>"$LOG" 2>&1 || falha "não consegui instalar os programas"
fi

passo "4/6 Baixando o modelo de transcrição (~470 MB)"
if [ ! -s "$KIT/modelos/ggml-small.bin" ] || [ "$(stat -f%z "$KIT/modelos/ggml-small.bin")" -lt 400000000 ]; then
  baixa "$MODELO_URL" "$KIT/modelos/ggml-small.bin.tmp" && mv "$KIT/modelos/ggml-small.bin.tmp" "$KIT/modelos/ggml-small.bin"
fi

passo "5/6 Instalando o motor de edição e a skill no Claude"
rm -rf "$KIT/motor" && cp -R "$PACOTE/motor" "$KIT/motor"
cp "$PACOTE/VERSAO" "$KIT/VERSAO" 2>/dev/null || true
cat > "$KIT/kit" <<EOF
#!/bin/bash
export KIT_EDICAO_PASTA="$PASTA"
exec "$KIT/env/bin/python3" "$KIT/motor/kit.py" "\$@"
EOF
chmod +x "$KIT/kit"
mkdir -p "$HOME/.claude/skills"
rm -rf "$HOME/.claude/skills/editar" "$HOME/.claude/skills/cipher-edits" && cp -R "$PACOTE/skills/cipher-edits" "$HOME/.claude/skills/cipher-edits"
sed -i '' -e "s#__PASTA__#$PASTA#g" -e "s#__KIT__#$KIT/kit#g" -e "s#__FFMPEG__#$KIT/env/bin/ffmpeg#g" "$HOME/.claude/skills/cipher-edits/SKILL.md"
# libera o motor e a pasta em qualquer pasta aberta no Claude (sem ficar pedindo "Permitir")
"$KIT/env/bin/python3" "$KIT/motor/permissoes.py" "$KIT/kit" "$KIT/env/bin/ffmpeg" "$KIT/env/bin/ffprobe" "$PASTA" >>"$LOG" 2>&1 || falha "não consegui liberar as permissões no Claude"

mkdir -p "$PASTA/1 - Meus videos" "$PASTA/2 - Referencias" "$PASTA/3 - Prontos" "$PASTA/_trabalho" "$PASTA/.claude"
if [ ! -f "$PASTA/CLAUDE.md" ]; then
  sed -e "s#__KIT__#$KIT/kit#g" -e "s#__FFMPEG__#$KIT/env/bin/ffmpeg#g" "$PACOTE/instalador/CLAUDE.modelo.md" > "$PASTA/CLAUDE.md"
fi
cat > "$PASTA/.claude/settings.json" <<EOF
{
  "permissions": {
    "defaultMode": "acceptEdits",
    "allow": [
      "Bash($KIT/kit:*)",
      "Bash($KIT/env/bin/ffmpeg:*)",
      "Bash($KIT/env/bin/ffprobe:*)",
      "Bash(ls:*)",
      "Read($PASTA/**)",
      "Read($HOME/.claude/skills/cipher-edits/**)"
    ]
  }
}
EOF

passo "6/6 Testando"
"$KIT/env/bin/ffmpeg" -v error -y -f lavfi -i "testsrc2=s=1080x1920:d=3" -f lavfi -i "sine=f=440:d=3" -shortest \
  -c:v libx264 -c:a aac "$KIT/teste.mp4" >>"$LOG" 2>&1 || falha "o ffmpeg não funcionou"
"$KIT/kit" info "$KIT/teste.mp4" >>"$LOG" 2>&1 || falha "o motor de edição não funcionou"
"$KIT/env/bin/whisper-cli" --help >/dev/null 2>&1 || falha "o reconhecimento de voz não funcionou"
rm -f "$KIT/teste.mp4"

echo "PRONTO!" | tee -a "$LOG"
echo ""
echo "Agora:"
echo "  1. Coloque seu vídeo na pasta '1 - Meus videos' (vai abrir agora)."
echo "  2. Abra o app do Claude, aba Code (qualquer pasta serve)."
echo "  3. Escreva ou fale: edita no Cipher Edits"
open "$PASTA" 2>/dev/null || true
open -a Claude 2>/dev/null || true
