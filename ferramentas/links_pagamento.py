"""Coloca os links de assinatura (Asaas ou outro) nos botões "Já testou? Assinar" da página de preços.

Uso: python ferramentas/links_pagamento.py LINK_BASICO LINK_PRO LINK_COMPLETO
Troca o botão "Com Pix" de cada plano. O botão "Com boleto ou cartão" (class="assinar outro") fica como está.
"""
import re, sys
from pathlib import Path

ARQ = Path(__file__).parent.parent / "index.html"
links = dict(zip(("basico", "pro", "completo"), sys.argv[1:4]))
t = ARQ.read_text()
for plano, url in links.items():
    if not url.startswith("https://"):
        sys.exit(f"link inválido para {plano}: {url}")
    t, n = re.subn(rf'<a class="assinar" data-plano="{plano}" href="[^"]*"( hidden)?( rel="noopener")?>',
                   f'<a class="assinar" data-plano="{plano}" href="{url}" rel="noopener">', t)
    print(plano, "ok" if n else "NÃO ENCONTRADO")
ARQ.write_text(t)
