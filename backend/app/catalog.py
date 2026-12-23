from dataclasses import dataclass


@dataclass(frozen=True)
class Bank:
    slug: str
    name: str
    color: str
    logo_url: str
    # Logo branco: precisa da cor do banco ao fundo, em vez da placa clara.
    logo_on_color: bool = False


def _bank(slug: str, name: str, color: str, logo_on_color: bool = False) -> Bank:
    return Bank(slug, name, color, f"/banks/{slug}.svg", logo_on_color)


BANKS: dict[str, Bank] = {
    bank.slug: bank
    for bank in (
        _bank("nubank", "Nubank", "#820AD1"),
        _bank("inter", "Inter", "#EA7100"),
        _bank("itau", "Itaú", "#FF6200"),
        _bank("bradesco", "Bradesco", "#E5173F"),
        _bank("santander", "Santander", "#EA1D25"),
        _bank("banco-do-brasil", "Banco do Brasil", "#FCFC30"),
        _bank("caixa", "Caixa", "#0033FF"),
        _bank("c6", "C6 Bank", "#242424"),
        _bank("picpay", "PicPay", "#11C76F"),
        _bank("mercado-pago", "Mercado Pago", "#FFE600"),
        _bank("btg", "BTG Pactual", "#001E61"),
        _bank("neon", "Neon", "#0030CE", logo_on_color=True),
    )
}

CATEGORIES: dict[str, str] = {
    "alimentacao": "Alimentação",
    "mercado": "Mercado",
    "transporte": "Transporte",
    "moradia": "Moradia",
    "saude": "Saúde",
    "lazer": "Lazer",
    "educacao": "Educação",
    "compras": "Compras",
    "assinaturas": "Assinaturas",
    "outros": "Outros",
}
