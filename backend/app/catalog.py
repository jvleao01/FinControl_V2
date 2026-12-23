from dataclasses import dataclass


@dataclass(frozen=True)
class Bank:
    slug: str
    name: str
    color: str
    logo_url: str


def _bank(slug: str, name: str, color: str) -> Bank:
    return Bank(slug, name, color, f"/banks/{slug}.svg")


BANKS: dict[str, Bank] = {
    bank.slug: bank
    for bank in (
        _bank("nubank", "Nubank", "#820AD1"),
        _bank("inter", "Inter", "#FF7A00"),
        _bank("itau", "Itaú", "#EC7000"),
        _bank("bradesco", "Bradesco", "#CC092F"),
        _bank("santander", "Santander", "#EC0000"),
        _bank("banco-do-brasil", "Banco do Brasil", "#FCFC30"),
        _bank("caixa", "Caixa", "#005CA9"),
        _bank("c6", "C6 Bank", "#242424"),
        _bank("picpay", "PicPay", "#21C25E"),
        _bank("mercado-pago", "Mercado Pago", "#00BCFF"),
        _bank("btg", "BTG Pactual", "#001E62"),
        _bank("neon", "Neon", "#00A5F0"),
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
