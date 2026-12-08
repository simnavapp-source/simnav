"""Chaves públicas de atualização embutidas no build.

A chave privada fica apenas nos secrets do GitHub Actions. No build de release,
preencha este dicionário com a chave pública correspondente:

    PUBLIC_KEYS = {"simnav-2026": "<base64 da chave pública Ed25519>"}

O manifesto informa ``signature.key_id``; o updater procura a chave aqui e,
depois, em ``updates.public_key`` / ``SIMNAV_UPDATE_PUBLIC_KEY``.
"""

PUBLIC_KEYS: dict = {}
