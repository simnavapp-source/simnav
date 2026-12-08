#!/usr/bin/env python3
"""Gera o par de chaves Ed25519 usado para assinar atualizações.

Uso:

    python tools/make_update_key.py --out build/keys

Saída:

* ``build/keys/private.b64`` — seed Ed25519 em base64. **Nunca versione.**
  Copie o conteúdo para o secret ``SIMNAV_UPDATE_PRIVATE_KEY`` no GitHub.
* ``build/keys/public.b64`` — chave pública em base64 (pode ser publicada).
"""

from __future__ import annotations

import argparse
import base64
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import make_update  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Gera chaves de assinatura do SimNav")
    parser.add_argument("--out", default="build/keys", help="pasta de saída")
    parser.add_argument("--force", action="store_true", help="sobrescreve chaves existentes")
    args = parser.parse_args(argv)

    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    output = Path(args.out)
    private_path = output / "private.b64"
    public_path = output / "public.b64"
    if private_path.exists() and not args.force:
        raise SystemExit(
            f"{private_path} já existe; use --force somente se quiser trocar a chave "
            "(releases antigas deixarão de ser aceitas)"
        )

    private = Ed25519PrivateKey.generate()
    seed = private.private_bytes(
        serialization.Encoding.Raw,
        serialization.PrivateFormat.Raw,
        serialization.NoEncryption(),
    )
    public = make_update.public_key_b64(private)

    output.mkdir(parents=True, exist_ok=True)
    private_path.write_text(base64.b64encode(seed).decode("ascii"), encoding="utf-8")
    public_path.write_text(public, encoding="utf-8")

    print(f"Chave privada (secret SIMNAV_UPDATE_PRIVATE_KEY): {private_path}")
    print(f"Chave pública : {public_path}")
    print(f"Chave pública (base64): {public}")
    print()
    print("Nunca versione a chave privada. Guarde também um backup seguro:")
    print("sem ela não é possível assinar novas atualizações para instalações existentes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
