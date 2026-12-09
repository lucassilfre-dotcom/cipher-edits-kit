#!/usr/bin/env python3
"""Motor do Kit de Edição com IA (Cipher Insight).

O Claude decide (o que cortar, onde entra cada B-roll, qual preset);
este script faz o trabalho pesado com ffmpeg + whisper.cpp, igual no Mac e no Windows.

Comandos:
  transcrever VIDEO                     -> _trabalho/<nome>/palavras.json
  cortar VIDEO [--pausa 0.35] [--remover 12-18,40-41]
                                        -> video sem pausas/erros + palavras retimadas
  referencia ARQUIVO_OU_LINK            -> baixa (se for link) e gera folha de quadros
  quadros VIDEO [--n 12]                -> folha de quadros (para o Claude conferir)
  info ARQUIVO                          -> duração, tamanho, fps
  renderizar PLANO.json                 -> MP4 final em "3 - Prontos"
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
FONTES = AQUI / "fonts"
BASE = Path(os.environ.get("KIT_EDICAO_PASTA", Path.home() / "Desktop" / "Cipher Edits"))
TRABALHO = BASE / "_trabalho"
PRONTOS = BASE / "3 - Prontos"
REFS = BASE / "2 - Referencias"
MODELO = Path(os.environ.get("KIT_EDICAO_MODELO", AQUI.parent / "modelos" / "ggml-small.bin"))
EXE = ".exe" if os.name == "nt" else ""


def bin_(nome):
    """Acha o executável no ambiente do kit (env/bin ou env/Library/bin no Windows)."""
    env = AQUI.parent / "env"
    for d in (env / "bin", env / "Library" / "bin", env / "Scripts", env):
        p = d / (nome + EXE)
        if p.exists():
            return str(p)
    achado = shutil.which(nome)
    if achado:
        return achado
    sys.exit(f"ERRO: não achei o programa '{nome}'. Rode o instalador de novo.")


def roda(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode != 0:
        sys.exit(f"ERRO ao rodar {Path(cmd[0]).name}:\n{r.stderr[-2500:]}")
    return r


def info(arq):
    r = roda([bin_("ffprobe"), "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(arq)])
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    out = {"duracao": round(float(d["format"]["duration"]), 3), "tem_audio": any(s["codec_type"] == "audio" for s in d["streams"])}
    if v:
        w, h = int(v["width"]), int(v["height"])
        rot = int((v.get("tags") or {}).get("rotate", 0) or 0)
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd:
                rot = int(sd["rotation"])
        if abs(rot) in (90, 270):
            w, h = h, w
        num, den = v.get("avg_frame_rate", "30/1").split("/")
        out.update(largura=w, altura=h, fps=round(float(num) / float(den or 1), 3) if float(den or 1) else 30)
    return out


def pasta_trab(video):
    p = TRABALHO / Path(video).stem
    p.mkdir(parents=True, exist_ok=True)
    return p


# ---------------------------------------------------------------- transcrever
def transcrever(video, idioma="pt"):
    trab = pasta_trab(video)
    wav = trab / "audio.wav"
    roda([bin_("ffmpeg"), "-y", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
    if not MODELO.exists():
        sys.exit(f"ERRO: modelo de transcrição não encontrado em {MODELO}. Rode o instalador de novo.")
    saida = trab / "whisper"
    roda([bin_("whisper-cli"), "-m", str(MODELO), "-l", idioma, "-ml", "1", "-sow", "-oj", "-of", str(saida), "-np", "-f", str(wav)])
    segs = json.loads((trab / "whisper.json").read_text(encoding="utf-8", errors="replace"))["transcription"]
    palavras = []
    for s in segs:
        t = s["text"].strip()
        if not t or re.fullmatch(r"\[.*\]|\(.*\)", t):
            continue
        a, b = s["offsets"]["from"] / 1000, s["offsets"]["to"] / 1000
        if palavras and not re.match(r"[\wÀ-ÿ]", t):  # pontuação solta gruda na anterior
            palavras[-1]["texto"] += t
            continue
        palavras.append({"i": len(palavras), "texto": t, "inicio": round(a, 3), "fim": round(max(b, a + 0.05), 3)})
    (trab / "palavras.json").write_text(json.dumps(palavras, ensure_ascii=False, indent=0), encoding="utf-8")
    wav.unlink(missing_ok=True)
    print(f"OK: {len(palavras)} palavras -> {trab / 'palavras.json'}")
    print(texto_com_indices(palavras))


def texto_com_indices(palavras, por_linha=12):
    linhas = []
    for k in range(0, len(palavras), por_linha):
        bloco = palavras[k:k + por_linha]
        linhas.append(f"[{bloco[0]['i']}–{bloco[-1]['i']} | {bloco[0]['inicio']:.1f}s] " + " ".join(p["texto"] for p in bloco))
    return "\n".join(linhas)


# ---------------------------------------------------------------- cortar
def faixas(spec):
    fora = set()
    for parte in filter(None, (spec or "").replace(" ", "").split(",")):
        a, _, b = parte.partition("-")
        fora.update(range(int(a), int(b or a) + 1))
    return fora


def cortar(video, pausa=0.35, remover="", folga_antes=0.08, folga_depois=0.15):
    trab = pasta_trab(video)
    palavras = json.loads((trab / "palavras.json").read_text(encoding="utf-8"))
    fora = faixas(remover)
    dur = info(video)["duracao"]
    if not [p for p in palavras if p["i"] not in fora]:
        sys.exit("ERRO: nada sobrou depois do corte.")
    # 1) silêncios de verdade, medidos no áudio (o Whisper estica as palavras por cima das pausas)
    # limiar relativo ao volume médio da gravação (carro, rua e ventilador têm ruído de fundo alto)
    rv = subprocess.run([bin_("ffmpeg"), "-v", "info", "-i", str(video), "-vn", "-af", "volumedetect", "-f", "null", "-"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"mean_volume: (-?[\d.]+)", rv.stderr)
    limiar = min(-25.0, float(m.group(1)) - 9) if m else -35.0
    r = subprocess.run([bin_("ffmpeg"), "-v", "info", "-i", str(video), "-vn", "-af", f"silencedetect=n={limiar:.1f}dB:d={pausa}", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    ini_s = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    fim_s = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    remover_t = []
    for k, a in enumerate(ini_s):
        b = fim_s[k] if k < len(fim_s) else dur
        a2, b2 = a + folga_depois, b - folga_antes
        if b2 - a2 > 0.05:
            remover_t.append((a2, b2))
    # 2) palavras que o Claude mandou tirar (erros, bastidor, repetição)
    for p in palavras:
        if p["i"] in fora:
            remover_t.append((p["inicio"], p["fim"]))
    # início antes da 1ª fala e fim depois da última
    fala = [p for p in palavras if p["i"] not in fora]
    remover_t += [(0, max(0, fala[0]["inicio"] - folga_antes)), (min(dur, fala[-1]["fim"] + folga_depois + 0.2), dur)]
    remover_t.sort()
    trechos, t = [], 0.0
    for a, b in remover_t:
        if a > t + 0.08:
            trechos.append([t, a])
        t = max(t, b)
    if dur > t + 0.08:
        trechos.append([t, dur])
    # novo tempo das palavras (mapeia pelo trecho onde cada palavra começa)
    def mapa(x):
        acc = 0.0
        for a, b in trechos:
            if x < a:
                return acc
            if x <= b:
                return acc + x - a
            acc += b - a
        return acc
    novas = []
    for p in fala:
        a, b = mapa(p["inicio"]), mapa(p["fim"])
        if b - a < 0.04:
            continue
        novas.append({"i": len(novas), "texto": p["texto"], "inicio": round(a, 3), "fim": round(b, 3)})
    t0 = sum(b - a for a, b in trechos)
    # render
    partes = []
    for k, (a, b) in enumerate(trechos):
        partes.append(f"[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[v{k}];[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={max(0, b - a - 0.012):.3f}:d=0.012[a{k}]")
    concat = "".join(f"[v{k}][a{k}]" for k in range(len(trechos))) + f"concat=n={len(trechos)}:v=1:a=1[v][a]"
    script = trab / "corte.txt"
    script.write_text(";".join(partes) + ";" + concat, encoding="utf-8")
    saida = trab / "cortado.mp4"
    roda([bin_("ffmpeg"), "-y", "-v", "error", "-i", str(video), "-/filter_complex", str(script), "-map", "[v]", "-map", "[a]",
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "aac", "-b:a", "256k", str(saida)])
    (trab / "palavras_cortado.json").write_text(json.dumps(novas, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"OK: {dur:.1f}s -> {t0:.1f}s ({len(trechos)} trechos). Vídeo: {saida}")
    print(f"Palavras retimadas: {trab / 'palavras_cortado.json'}")
    print(texto_com_indices(novas))


# ---------------------------------------------------------------- referencia / quadros
def folha(video, saida, n=12, largura=360):
    d = info(video)["duracao"]
    cols = 4
    linhas = (n + cols - 1) // cols
    fps = n / max(d, 0.1)
    roda([bin_("ffmpeg"), "-y", "-v", "error", "-i", str(video), "-vf",
          f"fps={fps:.5f},scale={largura}:-2,tile={cols}x{linhas}:padding=6:color=white", "-frames:v", "1", str(saida)])
    print(f"Folha de quadros ({n} quadros ao longo de {d:.1f}s): {saida}")


def referencia(alvo):
    REFS.mkdir(parents=True, exist_ok=True)
    if re.match(r"https?://", alvo):
        destino = REFS / "baixadas"
        destino.mkdir(exist_ok=True)
        r = roda([bin_("yt-dlp"), "-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mp4",
                  "--ffmpeg-location", str(Path(bin_("ffmpeg")).parent), "-o", str(destino / "%(title).60s.%(ext)s"),
                  "--print", "after_move:filepath", "--no-playlist", alvo])
        arq = Path(r.stdout.strip().splitlines()[-1])
    else:
        arq = Path(alvo)
    if arq.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
        print(f"Imagem de referência: {arq} (abra com a ferramenta de leitura de imagem)")
        return
    print(json.dumps(info(arq), ensure_ascii=False))
    folha(arq, TRABALHO / f"ref_{arq.stem[:40]}.jpg", n=16)


# ---------------------------------------------------------------- legendas (ASS)
def ass_cor(hexcor, alfa=0):
    h = hexcor.lstrip("#")
    return f"&H{alfa:02X}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def ass_tempo(t):
    t = max(0, t)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def blocos_legenda(palavras, max_palavras=3, max_chars=18):
    blocos, atual = [], []
    for p in palavras:
        if atual and (len(atual) >= max_palavras or len(" ".join(x["texto"] for x in atual + [p])) > max_chars
                      or p["inicio"] - atual[-1]["fim"] > 0.4):
            blocos.append(atual); atual = []
        atual.append(p)
        if re.search(r"[.!?]$", p["texto"]):
            blocos.append(atual); atual = []
    if atual:
        blocos.append(atual)
    return blocos


PARADAS = set("a o e é de da do das dos que pra para por com sem um uma uns umas no na nos nas em ao à se eu você ele ela isso esse essa este esta aqui ali lá mais muito já não sim tem ter vai vou foi ser são está tá the to of".split())


def eventos_viral(leg, palavras, W, H, ocultar, bordas, janelas, cor, destaque):
    """Legenda "título viral": em cada frase, palavras de entrada pequenas em cima, UMA palavra-chave enorme
    (entra com desfoque subindo quando é falada) e o resto pequeno embaixo, alinhado à direita."""
    grande = int(leg.get("tamanho", 150)); peq = int(leg.get("tamanho_pequeno", 46))
    y0 = int(leg.get("y", round(H * 0.66))); y_div = int(leg.get("y_dividida", H // 2 + 220))
    chaves = {c.lower().strip(".,!?") for c in leg.get("chaves", [])}
    limpa = lambda t: t.replace("{", "(").replace("}", ")")
    caixa_txt = (lambda t: t.upper()) if leg.get("maiusculas") else (lambda t: t.lower())
    out = []
    blocos = blocos_legenda(palavras, leg.get("max_palavras", 6), leg.get("max_caracteres", 34))
    for nb, bl in enumerate(blocos):
        a = bl[0]["inicio"]
        prox = blocos[nb + 1][0]["inicio"] if nb + 1 < len(blocos) else 1e9
        b = min(bl[-1]["fim"] + 0.3, prox)
        nucleo = lambda w: w["texto"].lower().strip(".,!?;:")
        cands = [i for i, w in enumerate(bl) if nucleo(w) in chaves] or \
                sorted(range(len(bl)), key=lambda i: (nucleo(bl[i]) not in PARADAS, len(nucleo(bl[i]))), reverse=True)
        k = cands[0]
        chave = caixa_txt(bl[k]["texto"].strip(",;:"))
        lead = caixa_txt(" ".join(w["texto"] for w in bl[:k]))
        cauda = caixa_txt(" ".join(w["texto"] for w in bl[k + 1:]))
        tam = int(min(grande, 940 / max(1, len(chave) * 0.6)))
        meia = len(chave) * tam * 0.3   # meia largura aproximada da palavra-chave
        pontos = sorted({a, b, *[x for x in bordas if a < x < b]})
        for n_p in range(len(pontos) - 1):
            pa, pb = pontos[n_p], pontos[n_p + 1]
            if pb - pa < 0.02 or any(o0 <= (pa + pb) / 2 < o1 for o0, o1 in ocultar):
                continue
            y = y_div if any(d0 <= (pa + pb) / 2 < d1 for d0, d1 in janelas) else y0
            ent = n_p == 0
            x_esq, x_dir = int(W / 2 - meia), int(W / 2 + meia)
            if lead:
                anim = "\\fad(120,0)\\blur4\\t(0,160,\\blur0)" if ent else ""
                out.append(f"Dialogue: 0,{ass_tempo(pa)},{ass_tempo(pb)},Vp,,0,0,0,,{{\\an1\\pos({max(70, x_esq)},{int(y - tam * 0.78)}){anim}}}{limpa(lead)}")
            ki = max(pa, bl[k]["inicio"]) if ent else pa
            if ki < pb:
                anim = f"\\move({W // 2},{y + 34},{W // 2},{y},0,200)\\fad(90,0)\\blur8\\t(0,200,\\blur0)" if (ent or ki > pa) else f"\\pos({W // 2},{y})"
                out.append(f"Dialogue: 1,{ass_tempo(ki)},{ass_tempo(pb)},Vg,,0,0,0,,{{\\an5\\fs{tam}{anim}}}{limpa(chave)}")
            if cauda:
                ci = max(pa, bl[k + 1]["inicio"]) if ent else pa
                if ci < pb:
                    anim = "\\fad(120,0)\\blur4\\t(0,160,\\blur0)" if (ent or ci > pa) else ""
                    out.append(f"Dialogue: 0,{ass_tempo(ci)},{ass_tempo(pb)},Vp,,0,0,0,,{{\\an9\\pos({min(W - 70, x_dir)},{int(y + tam * 0.5)}){anim}}}{limpa(cauda)}")
    estilos = [f"Style: Vp,{leg.get('fonte_pequena', 'Inter')},{peq},{ass_cor(cor)},{ass_cor(cor)},{ass_cor('#000000')},{ass_cor('#000000', 0x70)},0,0,0,0,100,100,-1,0,1,0,2,5,60,60,0,1",
               f"Style: Vg,{leg.get('fonte', 'Montserrat ExtraBold')},{grande},{ass_cor(destaque)},{ass_cor(destaque)},{ass_cor('#000000')},{ass_cor('#000000', 0x60)},0,0,0,0,100,100,{leg.get('espacamento', -3)},0,1,0,3,5,60,60,0,1"]
    return estilos, out


def gerar_ass(plano, W, H, saida, janelas_divididas, bordas=()):
    leg = plano.get("legenda") or {}
    tit = plano.get("titulo") or {}
    fonte = leg.get("fonte", "Montserrat ExtraBold")
    tam = int(leg.get("tamanho", 78 if H > W else 64))
    cor, destaque = leg.get("cor", "#FFFFFF"), leg.get("destaque", "#FFD400")
    contorno = leg.get("contorno", 6)
    caixa = leg.get("caixa", False)
    ocultar = [tuple(x) for x in leg.get("ocultar", [])]
    bordas = sorted(set(round(b, 3) for b in bordas))
    maiusc = leg.get("maiusculas", True)
    minusc = leg.get("minusculas", False)
    neg = -1 if leg.get("negrito") else 0
    esp = leg.get("espacamento", 0)
    desfoque = f"\\blur{leg['desfoque']}" if leg.get("desfoque") else ""
    y_leg = int(leg.get("y", round(H * 0.64)))
    y_div = int(leg.get("y_dividida", H // 2))
    linhas = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        (f"Style: Leg,{fonte},{tam},{ass_cor(cor)},{ass_cor(cor)},{ass_cor(leg.get('cor_caixa', '#000000'), 0x40)},{ass_cor('#000000', 0x80)},{neg},0,0,0,100,100,{esp},0,3,12,0,5,60,60,0,1"
         if caixa else f"Style: Leg,{fonte},{tam},{ass_cor(cor)},{ass_cor(cor)},{ass_cor(leg.get('cor_contorno', '#000000'))},{ass_cor('#000000', leg.get('sombra_alfa', 0x80))},{neg},0,0,0,100,100,{esp},0,1,{contorno},{leg.get('sombra', 2)},5,60,60,0,1"),
        f"Style: Tit,{tit.get('fonte', fonte)},{int(tit.get('tamanho', 96 if H > W else 80))},{ass_cor(tit.get('cor', '#FFFFFF'))},{ass_cor('#FFFFFF')},{ass_cor(tit.get('fundo', '#000000'))},{ass_cor(tit.get('fundo', '#000000'), 0x30)},0,0,0,0,100,100,0,0,{3 if tit.get('caixa', True) else 1},{14 if tit.get('caixa', True) else 6},0,8,80,80,0,1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    if leg.get("ativa", True) and leg.get("palavras") and leg.get("modo") == "viral":
        palavras = json.loads(Path(leg["palavras"]).read_text(encoding="utf-8"))
        est_v, ev = eventos_viral(leg, palavras, W, H, ocultar, bordas, janelas_divididas, cor, destaque)
        i = linhas.index("[Events]") - 1
        linhas[i:i] = est_v
        linhas += ev
    elif leg.get("ativa", True) and leg.get("palavras"):
        palavras = json.loads(Path(leg["palavras"]).read_text(encoding="utf-8"))
        blocos = blocos_legenda(palavras, leg.get("max_palavras", 3), leg.get("max_caracteres", 18))
        for nb, bloco in enumerate(blocos):
            prox = blocos[nb + 1][0]["inicio"] if nb + 1 < len(blocos) else 1e9
            for k, p in enumerate(bloco):
                ini = p["inicio"]
                fim = bloco[k + 1]["inicio"] if k + 1 < len(bloco) else min(p["fim"] + 0.25, prox)
                if fim - ini < 0.02:
                    continue
                # corta a legenda nas bordas das imagens de apoio e zooms (tolerância zero)
                pontos = [ini] + [b for b in bordas if ini < b < fim] + [fim]
                pedacos = [(pontos[i], pontos[i + 1]) for i in range(len(pontos) - 1)]
                txt = []
                for j, q in enumerate(bloco):
                    w = q["texto"].upper() if maiusc else (q["texto"].lower() if minusc else q["texto"])
                    w = w.replace("{", "(").replace("}", ")")
                    txt.append(f"{{\\c{ass_cor(destaque)}}}{w}{{\\c{ass_cor(cor)}}}" if j == k else w)
                for n_p, (a, b) in enumerate(pedacos):
                    if b - a < 0.02 or any(o0 <= (a + b) / 2 < o1 for o0, o1 in ocultar):
                        continue
                    y = y_div if any(d0 <= (a + b) / 2 < d1 for d0, d1 in janelas_divididas) else y_leg
                    pop = "{\\fscx108\\fscy108\\t(0,90,\\fscx100\\fscy100)}" if (k == 0 and n_p == 0 and leg.get("pop", True)) else ""
                    linhas.append(f"Dialogue: 0,{ass_tempo(a)},{ass_tempo(b)},Leg,,0,0,0,,{{\\pos({W // 2},{y}){desfoque}}}{pop}" + " ".join(txt))
    for chave in ("titulo", "titulo_final"):
        tt = plano.get(chave) or {}
        if not tt.get("texto"):
            continue
        t = tt["texto"].replace("\n", "\\N")
        y = int(tt.get("y", round(H * 0.16)))
        cores = ""
        if chave == "titulo_final" or tt.get("cor") or tt.get("fundo"):
            cores = f"\\1c{ass_cor(tt.get('cor', '#FFFFFF'))}\\3c{ass_cor(tt.get('fundo', '#000000'))}\\4c{ass_cor(tt.get('fundo', '#000000'))}"
        linhas.append(f"Dialogue: 1,{ass_tempo(tt.get('inicio', 0))},{ass_tempo(tt.get('fim', 3))},Tit,,0,0,0,,{{\\pos({W // 2},{y})\\fad(150,200){cores}}}{t}")
    Path(saida).write_text("\n".join(linhas) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- renderizar
FORMATOS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}


def cobrir(w, h):
    return f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1"


def renderizar(plano_arq):
    plano_arq = Path(plano_arq)
    plano = json.loads(plano_arq.read_text(encoding="utf-8"))
    base_dir = plano_arq.parent
    rel = lambda p: str((base_dir / p).resolve()) if p and not Path(p).is_absolute() else p
    video = rel(plano["video"])
    W, H = FORMATOS[plano.get("formato", "9:16")]
    fps = plano.get("fps", 30)
    dur = info(video)["duracao"]
    zoom = plano.get("zoom_rosto", 1.0)  # leve punch-in no apresentador
    rosto_y = plano.get("rosto_y", 0.35)  # altura do rosto no vídeo (0 = topo, 1 = base), usada na tela dividida

    entradas = ["-i", video]
    c = plano.get("cor") or {}
    eq = f",eq=contrast={c.get('contraste', 1.0)}:saturation={c.get('saturacao', 1.0)}:brightness={c.get('brilho', 0.0)}:gamma={c.get('gama', 1.0)}" if c else ""
    filtros = [f"[0:v]fps={fps},{cobrir(int(W * zoom) // 2 * 2, int(H * zoom) // 2 * 2)},crop={W}:{H}{eq}[base0]"]
    zooms = plano.get("zooms", [])
    if zooms:
        filtros.append(f"[base0]split={len(zooms) + 1}" + "".join(f"[z{k}]" for k in range(len(zooms) + 1)))
        atualz = "z0"
        for k, zm in enumerate(zooms, 1):
            e = zm.get("escala", 1.2)
            cw, ch = int(W / e) // 2 * 2, int(H / e) // 2 * 2
            cy = f"max(0,min({H}-{ch},{H}*{zm.get('rosto_y', rosto_y)}-{ch}/2.6))"
            filtros.append(f"[z{k}]crop={cw}:{ch}:(iw-{cw})/2:'{cy}',scale={W}:{H}[zz{k}]")
            filtros.append(f"[{atualz}][zz{k}]overlay=0:0:enable='between(t,{zm['inicio']:.3f},{zm['fim']:.3f})'[zo{k}]")
            atualz = f"zo{k}"
        filtros.append(f"[{atualz}]null[base0z]")
        base_nome = "base0z"
    else:
        base_nome = "base0"
    brolls = plano.get("brolls", [])
    divididas = [(b["inicio"], b["fim"]) for b in brolls if b.get("modo") == "dividida"]
    divididas += [(m["inicio"], m["inicio"] + info(rel(m["arquivo"]))["duracao"]) for m in plano.get("motions", []) if m.get("modo") == "dividida"]
    atual = base_nome
    if divididas:
        en = "+".join(f"between(t,{a},{b})" for a, b in divididas)
        filtros.append(f"[{base_nome}]split[bA][bB]")
        # metade de baixo: o apresentador recortado na altura do rosto
        cy = f"max(0,min(ih-{H // 2},ih*{rosto_y}-{H // 4}))"
        filtros.append(f"[bB]crop={W}:{H // 2}:0:'{cy}'[meia]")
        filtros.append(f"[bA][meia]overlay=0:{H // 2}:enable='{en}'[base1]")
        atual = "base1"
    n_in = 1
    for k, b in enumerate(brolls):
        arq = rel(b["arquivo"])
        dur_b = b["fim"] - b["inicio"]
        imagem = Path(arq).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
        if imagem:
            entradas += ["-loop", "1", "-t", f"{dur_b:.3f}", "-i", arq]
        else:
            entradas += ["-ss", f"{b.get('de', 0):.3f}", "-t", f"{dur_b:.3f}", "-i", arq]
        bw, bh = (W, H // 2) if b.get("modo") == "dividida" else (W, H)
        zoomlento = ",zoompan=z='min(zoom+0.0008,1.08)':d=1:s=%dx%d:fps=%d" % (bw, bh, fps) if imagem else ""
        filtros.append(f"[{n_in}:v]fps={fps},{cobrir(bw, bh)}{zoomlento}{eq},setpts=PTS-STARTPTS+{b['inicio']:.3f}/TB[b{k}]")
        nova = f"ov{k}"
        filtros.append(f"[{atual}][b{k}]overlay=0:0:eof_action=pass:enable='between(t,{b['inicio']:.3f},{b['fim']:.3f})'[{nova}]")
        atual = nova
        n_in += 1

    for k, m in enumerate(plano.get("motions", [])):
        entradas += ["-i", rel(m["arquivo"])]
        dm = info(rel(m["arquivo"]))["duracao"]
        x, y = m.get("x", 0), m.get("y", 0)
        escala = f",scale={m['largura']}:-2" if m.get("largura") else ""
        filtros.append(f"[{n_in}:v]fps={fps},format=rgba{escala},setpts=PTS-STARTPTS+{m['inicio']:.3f}/TB[m{k}]")
        filtros.append(f"[{atual}][m{k}]overlay={x}:{y}:eof_action=pass:enable='between(t,{m['inicio']:.3f},{m['inicio'] + dm:.3f})'[mo{k}]")
        atual = f"mo{k}"
        n_in += 1

    trab = TRABALHO / "_render"
    trab.mkdir(parents=True, exist_ok=True)
    fontes_trab = trab / "fonts"
    if fontes_trab.exists():
        shutil.rmtree(fontes_trab)
    shutil.copytree(FONTES, fontes_trab)
    for extra in (plano.get("fontes_extras") or []):
        shutil.copy(rel(extra), fontes_trab)
    if (plano.get("legenda") or {}).get("palavras"):
        plano["legenda"]["palavras"] = rel(plano["legenda"]["palavras"])
    bordas = [x for b in brolls for x in (b["inicio"], b["fim"])] + [x for z in zooms for x in (z["inicio"], z["fim"])]
    gerar_ass(plano, W, H, trab / "legenda.ass", divididas, bordas)
    filtros.append(f"[{atual}]subtitles=legenda.ass:fontsdir=fonts,format=yuv420p[vfinal]")

    # áudio: voz normalizada + música baixa
    vol_voz = plano.get("volume_voz_db", 0)
    limpa = "afftdn=nf=-28," if plano.get("limpar_voz") else ""
    filtros.append(f"[0:a]{limpa}loudnorm=I=-14:TP=-1.5:LRA=11,volume={vol_voz}dB,aresample=48000[voz]")
    mus = plano.get("musica")
    if mus and mus.get("arquivo"):
        entradas += ["-stream_loop", "-1", "-i", rel(mus["arquivo"])]
        vol = mus.get("volume_db", -24)
        fo = mus.get("fade_saida", 1.5)
        de = mus.get("de", 0)
        atraso = 0.0
        if "virada_no_arquivo" in mus:  # a virada da música cai no momento certo do vídeo
            de = mus["virada_no_arquivo"] - mus.get("virada_no_video", 0)
            if de < 0:
                atraso, de = -de, 0
        ini_m = mus.get("inicio_no_video", 0.0)
        atraso += ini_m
        adelay = f",adelay={int(atraso * 1000)}:all=1" if atraso > 0 else ""
        filtros.append(f"[{n_in}:a]atrim={de:.3f}:{de + dur:.3f},asetpts=PTS-STARTPTS,volume={vol}dB,"
                       f"afade=t=in:d=0.4{adelay},afade=t=out:st={max(0, dur - fo):.3f}:d={fo},aresample=48000[mus0]")
        if mus.get("abaixar_sob_voz", True):
            filtros.append("[voz]asplit[voz1][vozsc]")
            filtros.append("[mus0][vozsc]sidechaincompress=threshold=0.02:ratio=4:attack=30:release=500:makeup=1[mus]")
            filtros.append("[voz1][mus]amix=inputs=2:duration=first:normalize=0[afinal]")
        else:
            filtros.append("[voz][mus0]amix=inputs=2:duration=first:normalize=0[afinal]")
        n_in += 1
    else:
        filtros.append("[voz]anull[afinal]")

    (trab / "filtro.txt").write_text(";\n".join(filtros), encoding="utf-8")
    PRONTOS.mkdir(parents=True, exist_ok=True)
    saida = Path(plano["saida"]) if plano.get("saida") else PRONTOS / (Path(plano["video"]).parent.name + ".mp4")
    if not saida.is_absolute():
        saida = PRONTOS / saida
    cmd = [bin_("ffmpeg"), "-y", "-v", "error", *entradas, "-/filter_complex", "filtro.txt", "-map", "[vfinal]", "-map", "[afinal]",
           "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", plano.get("velocidade", "medium"), "-crf", "19", "-r", str(fps),
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(saida)]
    roda(cmd, cwd=trab)
    print(f"PRONTO: {saida}")
    folha(saida, trab / "conferencia.jpg", n=12)


# ---------------------------------------------------------------- música e rosto
def musica(arq):
    """Mapa de energia da música (a cada 0,5 s) com sugestão de virada e de fim."""
    import array, math
    r = subprocess.run([bin_("ffmpeg"), "-v", "error", "-i", str(arq), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True)
    if r.returncode != 0:
        sys.exit("ERRO: não consegui ler a música.")
    a = array.array("h", r.stdout)
    passo = 4000
    rms = [math.sqrt(sum(x * x for x in a[i:i + passo]) / max(1, len(a[i:i + passo]))) for i in range(0, len(a), passo)]
    mx = max(rms) or 1
    db = [20 * math.log10(max(x, 1) / mx) for x in rms]
    print(f"Duração {len(a) / 8000:.1f}s. Energia (0 dB = máximo), cada linha = 2 s:")
    for i in range(0, len(db), 4):
        m = sum(db[i:i + 4]) / len(db[i:i + 4])
        print(f"{i * 0.5:6.1f}s {'#' * max(0, int((m + 30) / 1.5)):<20} {m:5.1f} dB")
    media = lambda i, n: sum(db[i:i + n]) / max(1, len(db[i:i + n]))
    cands = [(media(i, 8) - media(i - 8, 8), i * 0.5) for i in range(8, len(db) - 8)]
    salto, t = max(cands) if cands else (0, 0)
    fim = next((i * 0.5 for i in range(len(db) - 1, 0, -1) if db[i] > -18), len(db) * 0.5)
    print(f"Sugestão: virada em {t:.1f}s (sobe {salto:.1f} dB). Música forte até {fim:.1f}s.")
    print('No plano: "musica": {"arquivo": ..., "virada_no_arquivo": %.1f, "virada_no_video": <fim do gancho>}' % t)


def rosto(video):
    """Folha com 3 quadros e linhas de altura (0–100%) para achar o rosto e a área livre."""
    d = info(video)["duracao"]
    trab = TRABALHO
    trab.mkdir(parents=True, exist_ok=True)
    linhas = ",".join(f"drawbox=x=0:y=ih*{k / 10}:w=iw:h=3:color=yellow@0.8:t=fill,"
                      f"drawtext=fontfile=Montserrat-ExtraBold.ttf:text='{k * 10}':x=12:y=h*{k / 10}+6:fontsize=h/28:fontcolor=yellow:borderw=3"
                      for k in range(1, 10))
    saidas = []
    for n, t in enumerate((d * 0.2, d * 0.5, d * 0.8)):
        o = trab / f"rosto_{n}.jpg"
        roda([bin_("ffmpeg"), "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(Path(video).resolve()), "-frames:v", "1",
              "-vf", f"scale=540:-2,{linhas}", str(o)], cwd=str(FONTES))
        saidas.append(o)
    final = trab / f"rosto_{Path(video).stem}.jpg"
    roda([bin_("ffmpeg"), "-y", "-v", "error", *sum((["-i", str(o)] for o in saidas), []), "-filter_complex", "hstack=3", str(final)])
    for o in saidas:
        o.unlink()
    print(f"Folha com linhas de altura: {final}. Anote onde fica o rosto (ex.: 25%–45%) e use rosto_y = centro/100.")


# ---------------------------------------------------------------- atualizar (GitHub)
REPO = "lucassilfre-dotcom/cipher-edits-kit"


def _posix(p):
    p = str(p).replace("\\", "/")
    return "/" + p[0].lower() + p[2:] if len(p) > 1 and p[1] == ":" else p


def atualizar(forcar=False):
    """Baixa a versão nova do kit (skill, presets, motor) se houver. Rápido quando já está em dia."""
    import urllib.request, zipfile, io
    kit_dir = AQUI.parent
    local = (kit_dir / "VERSAO").read_text().strip() if (kit_dir / "VERSAO").exists() else "0"
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/contents/VERSAO?ref=main",
                                     headers={"Accept": "application/vnd.github.raw", "User-Agent": "cipher-edits"})
        remota = urllib.request.urlopen(req, timeout=10).read().decode().strip()
    except Exception as e:
        print(f"Sem internet para conferir atualização ({e.__class__.__name__}); seguindo com a versão {local}.")
        return
    faltando = [n for n in ("ffmpeg", "ffprobe", "whisper-cli", "yt-dlp") if not _tem(n)] + ([] if MODELO.exists() else ["modelo"])
    if remota == local and not forcar and not faltando:
        extras()
        print(f"Cipher Edits em dia (versão {local}).")
        return
    print(f"Atualizando Cipher Edits {local} -> {remota}...")
    dados = urllib.request.urlopen(f"https://codeload.github.com/{REPO}/zip/refs/heads/main", timeout=120).read()
    tmp = Path(tempfile.mkdtemp())
    zipfile.ZipFile(io.BytesIO(dados)).extractall(tmp)
    pacote = next(tmp.iterdir())
    if faltando:
        print(f"Faltam programas ({', '.join(faltando)}); rodando o instalador (pode levar alguns minutos)...")
        if os.name == "nt":
            cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(pacote / "instalador" / "instalar-windows.ps1")]
        else:
            cmd = ["bash", str(pacote / "instalador" / "instalar-mac.sh")]
        r = subprocess.run(cmd, env={**os.environ, "KIT_SEM_PERGUNTA": "1", "KIT_EDICAO_PASTA": str(BASE)})
        if r.returncode != 0:
            sys.exit("ERRO: o instalador falhou; veja o arquivo cipher-edits-instalacao.log na pasta do usuário.")
    else:
        # motor
        for f in (pacote / "motor").rglob("*"):
            if f.is_file():
                dest = AQUI / f.relative_to(pacote / "motor")
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(f, dest)
        # skill com os caminhos desta máquina
        shutil.rmtree(Path.home() / ".claude" / "skills" / "editar", ignore_errors=True)  # nome antigo
        skill = Path.home() / ".claude" / "skills" / "cipher-edits"
        if skill.exists():
            shutil.rmtree(skill)
        shutil.copytree(pacote / "skills" / "cipher-edits", skill)
        txt = (skill / "SKILL.md").read_text(encoding="utf-8")
        txt = txt.replace("__PASTA__", _posix(BASE)).replace("__KIT__", _posix(kit_dir / "kit")).replace("__FFMPEG__", _posix(bin_("ffmpeg")))
        (skill / "SKILL.md").write_text(txt, encoding="utf-8")
    (kit_dir / "VERSAO").write_text(remota)
    shutil.rmtree(tmp, ignore_errors=True)
    extras()
    print(f"OK: Cipher Edits atualizado para a versão {remota}. Leia de novo a skill cipher-edits antes de continuar.")


def _tem(nome):
    env = AQUI.parent / "env"
    return any((d / (nome + EXE)).exists() for d in (env / "bin", env / "Library" / "bin", env / "Scripts", env))


# ---------------------------------------------------------------- extras: HyperFrames (motions) + skills
HF_VERSAO = "0.7.109"
HF_SKILLS = ("hyperframes", "hyperframes-cli", "hyperframes-registry")


def _node_bin(nome):
    env = AQUI.parent / "env"
    cands = [env / nome] if os.name != "nt" else [env / (nome + ".cmd"), env / (nome + ".exe")]
    cands = [env / "bin" / nome] + cands
    return next((str(c) for c in cands if c.exists()), None)


def hf_bin():
    d = AQUI.parent / "hf" / "node_modules" / ".bin"
    for n in ("hyperframes.cmd", "hyperframes"):
        if (d / n).exists():
            return str(d / n)
    return None


def extras():
    """Instala o que falta para motions: Node, HyperFrames, Chrome de render e as skills do HyperFrames."""
    import urllib.request, zipfile, io
    kit_dir = AQUI.parent
    marca = kit_dir / "hf" / ".pronto"
    skills = Path.home() / ".claude" / "skills"
    falta_skill = [n for n in HF_SKILLS if not (skills / n / "SKILL.md").exists()]
    if marca.exists() and marca.read_text().strip() == HF_VERSAO and not falta_skill:
        return
    print("Baixando o HyperFrames (motions animados) — só na primeira vez, alguns minutos...")
    env = os.environ.copy()
    if not _node_bin("node"):
        mm = kit_dir / ("micromamba.exe" if os.name == "nt" else "micromamba")
        roda([str(mm), "install", "-y", "-p", str(kit_dir / "env"), "-c", "conda-forge", "nodejs=22"],
             env={**env, "MAMBA_ROOT_PREFIX": str(kit_dir / "mamba")})
    node_dir = str(Path(_node_bin("node")).parent)
    env["PATH"] = node_dir + os.pathsep + str(Path(bin_("ffmpeg")).parent) + os.pathsep + env.get("PATH", "")
    hf = kit_dir / "hf"
    hf.mkdir(exist_ok=True)
    if not (hf / "package.json").exists():
        (hf / "package.json").write_text('{"name":"cipher-edits-hf","private":true}')
    if not hf_bin() or not marca.exists() or marca.read_text().strip() != HF_VERSAO:
        roda([_node_bin("npm"), "install", "--no-audit", "--no-fund", f"hyperframes@{HF_VERSAO}"], cwd=hf, env=env)
        roda([hf_bin(), "browser", "ensure"], cwd=hf, env=env)
    # skills oficiais do HyperFrames (Apache-2.0), baixadas da fonte
    if falta_skill or not marca.exists():
        dados = urllib.request.urlopen("https://codeload.github.com/heygen-com/hyperframes/zip/refs/heads/main", timeout=180).read()
        z = zipfile.ZipFile(io.BytesIO(dados))
        raiz = z.namelist()[0].split("/")[0]
        for nome in HF_SKILLS:
            pre = f"{raiz}/skills/{nome}/"
            if (skills / nome).exists():
                shutil.rmtree(skills / nome)
            for item in z.namelist():
                if item.startswith(pre) and not item.endswith("/"):
                    dest = skills / nome / item[len(pre):]
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(z.read(item))
    marca.write_text(HF_VERSAO)
    print("OK: HyperFrames pronto (motions).")


def novo_motion(pasta, formato="9:16", duracao=3.0):
    """Cria uma composição HyperFrames vazia (fundo transparente) para um motion."""
    if not hf_bin():
        extras()
    pasta = Path(pasta).resolve()
    pasta.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PATH"] = str(Path(_node_bin("node")).parent) + os.pathsep + env.get("PATH", "")
    env["HYPERFRAMES_SKIP_SKILLS"] = "1"
    res = {"9:16": "portrait", "16:9": "landscape", "1:1": "square"}.get(formato, "portrait")
    roda([hf_bin(), "init", pasta.name, "--example", "blank", "--resolution", res, "--non-interactive"], cwd=str(pasta.parent), env=env)
    print(f"OK: composição criada em {pasta}. Edite o index.html (fundo transparente, duração {duracao}s) e rode: motion")


def _skill_dir():
    return Path(os.environ.get("KIT_SKILL_DIR", Path.home() / ".claude" / "skills" / "cipher-edits"))


def criar_motion(tipo, estilo, saida, dados="{}", dur=3.0):
    """Motion pronto: tipo (gancho, numero, lista, cta, selo) no estilo escolhido, fundo transparente."""
    sk = _skill_dir()
    est_arq = sk / "estilos" / f"{estilo}.json"
    if not est_arq.exists():
        sys.exit(f"ERRO: estilo '{estilo}' não existe. Opções: " + ", ".join(p.stem for p in (sk / "estilos").glob("*.json")))
    est = json.loads(est_arq.read_text(encoding="utf-8"))
    d = json.loads(dados) if isinstance(dados, str) else dados
    d["tipo"] = tipo
    vars_ = dict(est["vars"])
    if "y" in d:
        vars_["--y"] = f"{int(d['y'])}px"
    base = TRABALHO / "_motions" / "_base"
    if not (base / "hyperframes.json").exists():
        if base.exists():
            shutil.rmtree(base)
        novo_motion(base)
    pasta = TRABALHO / "_motions" / Path(saida).stem
    if pasta.exists():
        shutil.rmtree(pasta)
    shutil.copytree(base, pasta, ignore=shutil.ignore_patterns("node_modules", "renders"))
    if (pasta / "fonts").exists():
        shutil.rmtree(pasta / "fonts")
    shutil.copytree(FONTES, pasta / "fonts")
    html = (sk / "motions" / est.get("template", "base.html")).read_text(encoding="utf-8")
    html = (html.replace("/*VARS*/", " ".join(f"{k}: {v};" for k, v in vars_.items()))
                .replace("__CLASSES__", est.get("classes", ""))
                .replace("__DUR__", f"{float(dur):g}")
                .replace("__DADOS__", json.dumps(d, ensure_ascii=False)))
    (pasta / "index.html").write_text(html, encoding="utf-8")
    motion(pasta, saida)


def motion(pasta, saida):
    """Renderiza uma composição HyperFrames com fundo transparente (.mov) para pôr por cima do vídeo."""
    if not hf_bin():
        extras()
    env = os.environ.copy()
    env["PATH"] = str(Path(_node_bin("node")).parent) + os.pathsep + str(Path(bin_("ffmpeg")).parent) + os.pathsep + env.get("PATH", "")
    saida = str(Path(saida).resolve())
    roda([hf_bin(), "render", "--format", "mov", "-o", saida, "--quiet"], cwd=str(Path(pasta).resolve()), env=env)
    print(f"OK: motion com fundo transparente -> {saida}")
    print(json.dumps(info(saida), ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("transcrever"); s.add_argument("video"); s.add_argument("--idioma", default="pt")
    s = sub.add_parser("cortar"); s.add_argument("video"); s.add_argument("--pausa", type=float, default=0.35); s.add_argument("--remover", default="")
    s = sub.add_parser("referencia"); s.add_argument("alvo")
    s = sub.add_parser("quadros"); s.add_argument("video"); s.add_argument("--n", type=int, default=12)
    s = sub.add_parser("info"); s.add_argument("arquivo")
    s = sub.add_parser("renderizar"); s.add_argument("plano")
    s = sub.add_parser("musica"); s.add_argument("arquivo")
    s = sub.add_parser("rosto"); s.add_argument("video")
    s = sub.add_parser("atualizar"); s.add_argument("--forcar", action="store_true")
    s = sub.add_parser("motion"); s.add_argument("pasta"); s.add_argument("saida")
    s = sub.add_parser("criar-motion"); s.add_argument("tipo"); s.add_argument("estilo"); s.add_argument("saida"); s.add_argument("--dados", default="{}"); s.add_argument("--dur", type=float, default=3.0)
    s = sub.add_parser("novo-motion"); s.add_argument("pasta"); s.add_argument("--formato", default="9:16")
    a = ap.parse_args()
    if a.cmd == "transcrever": transcrever(a.video, a.idioma)
    elif a.cmd == "cortar": cortar(a.video, a.pausa, a.remover)
    elif a.cmd == "referencia": referencia(a.alvo)
    elif a.cmd == "quadros": folha(a.video, TRABALHO / f"quadros_{Path(a.video).stem}.jpg", a.n)
    elif a.cmd == "info": print(json.dumps(info(a.arquivo), ensure_ascii=False, indent=1))
    elif a.cmd == "renderizar": renderizar(a.plano)
    elif a.cmd == "musica": musica(a.arquivo)
    elif a.cmd == "rosto": rosto(a.video)
    elif a.cmd == "atualizar": atualizar(a.forcar)
    elif a.cmd == "motion": motion(a.pasta, a.saida)
    elif a.cmd == "criar-motion": criar_motion(a.tipo, a.estilo, a.saida, a.dados, a.dur)
    elif a.cmd == "novo-motion": novo_motion(a.pasta, a.formato)


if __name__ == "__main__":
    main()
