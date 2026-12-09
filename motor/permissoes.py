"""Libera o motor do Cipher Edits e a pasta da pessoa nas configurações do Claude Code do usuário.

Uso: python permissoes.py KIT FFMPEG FFPROBE PASTA
Acrescenta só as regras do Cipher Edits em ~/.claude/settings.json (faz backup antes); não remove nada.
Assim a skill funciona em qualquer pasta aberta no Claude, sem pedir "Permitir" a cada passo.
"""
import json, shutil, sys
from pathlib import Path


def absoluto(p):
    """Regra de caminho absoluto do Claude Code: começa com //."""
    p = p.replace("\\", "/")
    if len(p) > 1 and p[1] == ":":  # C:/Users -> /c/Users
        p = "/" + p[0].lower() + p[2:]
    return "/" + p if p.startswith("/") else "//" + p


def main():
    kit, ffmpeg, ffprobe, pasta = sys.argv[1:5]
    arq = Path.home() / ".claude" / "settings.json"
    arq.parent.mkdir(parents=True, exist_ok=True)
    dados = {}
    if arq.exists():
        dados = json.loads(arq.read_text(encoding="utf-8") or "{}")
        shutil.copy(arq, arq.with_name("settings.json.antes-cipher-edits"))
    perm = dados.setdefault("permissions", {})
    allow = perm.setdefault("allow", [])
    p = absoluto(pasta)
    regras = [f"Bash({kit}:*)", f'Bash("{kit}":*)', f"Bash({ffmpeg}:*)", f'Bash("{ffmpeg}":*)',
              f"Bash({ffprobe}:*)", f'Bash("{ffprobe}":*)',
              f"Read({p}/**)", f"Edit({p}/**)", f"Write({p}/**)"]
    for r in regras:
        if r not in allow:
            allow.append(r)
    dirs = perm.setdefault("additionalDirectories", [])
    pasta_n = pasta.replace("\\", "/")
    if pasta_n not in dirs:
        dirs.append(pasta_n)
    arq.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: permissões do Cipher Edits liberadas em {arq}")


if __name__ == "__main__":
    main()
