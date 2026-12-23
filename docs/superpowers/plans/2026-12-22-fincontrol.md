# FinControl Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Site de controle financeiro com lançamento manual, cartões, faturas, dashboard e parceiro opcional, pronto para Render + Neon.

**Architecture:** Um serviço: a FastAPI expõe `/api/*` e entrega o React compilado na mesma origem. As regras de dinheiro ficam em módulos Python separados das rotas. PostgreSQL (Neon) em produção; SQLite em desenvolvimento e testes, porque a máquina não tem Docker nem PostgreSQL.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy 2, Alembic, psycopg 3, pydantic-settings, argon2-cffi, Pillow, tzdata, pytest, httpx; Node 26 (só build), Vite, React em JavaScript, react-router, Recharts, Vitest, Testing Library.

**Spec:** `docs/superpowers/specs/2026-12-22-fincontrol-design.md`

## Global Constraints

- Dinheiro em centavos inteiros, campos com sufixo `_cents`. Nunca `float`.
- Disponível = saldo inicial + entradas − gastos no Pix − pagamentos de fatura feitos pelo usuário.
- Total = Disponível − soma das faturas em aberto. Pagamento de fatura não é gasto.
- "Hoje" sempre vem de `app.clock.today()`, no fuso `America/Sao_Paulo`.
- Toda consulta filtra pelo dono. Recurso de outro usuário responde 404.
- Erros da API em português, no campo `detail`.
- Nenhum emoji em interface, código ou documentação.
- Fotos e logos enviados ficam no banco, nunca em disco.
- Comandos de backend rodam em `backend/` com a venv ativa; os de frontend, em `frontend/`.
- Cada tarefa segue: escrever os testes, vê-los falhar, implementar, vê-los passar, commit.

## Review Focus

1. Lançamento às 22h em São Paulo, com o servidor em UTC: cai no dia e mês locais (Tarefa 4).
2. Valor digitado como `1.234,56`, `1234,5` ou `R$ 50`: interpretado certo; texto inválido é recusado, nunca vira zero (Tarefa 10).
3. Excluir ou reduzir um gasto de fatura já paga: recusado com explicação, sem gerar dívida negativa (Tarefa 7).
4. Fechamento ou parcela no dia 31 em mês curto: usa o último dia do mês (Tarefa 4).
5. Vínculo desfeito: o acesso aos dados do outro termina na hora, mas os pagamentos permanecem (Tarefa 8).

## Estrutura de arquivos

```
backend/
  app/main.py            app, erros, verificação de origem, entrega do React
  app/config.py          Settings
  app/db.py              engine, sessão, Base
  app/models.py          todas as tabelas
  app/clock.py           today()
  app/security.py        hash, sessões, limite de tentativas
  app/deps.py            current_user, view_owner
  app/images.py          validação de imagens
  app/catalog.py         bancos e categorias
  app/domain.py          funções puras: datas, parcelas, rateio, normalização
  app/ledger.py          consultas de saldo, dívida e dashboard
  app/routers/           auth, profile, cards, expenses, incomes, payments, partner, dashboard
  alembic/  tests/  requirements.txt  requirements-dev.txt
frontend/
  index.html  public/banks/
  src/lib/               api.js, money.js
  src/context/           AuthContext.jsx, ThemeContext.jsx
  src/components/ui/     peças visuais trocáveis pelo React Bits
  src/components/        BankCard, FlowChart, formulários
  src/pages/  src/styles/
build.sh  start.sh  render.yaml  .env.example  README.md
```

## Esquema do banco (criado na Tarefa 1)

| Tabela | Colunas além de `id` |
|---|---|
| users | username (único, minúsculo), display_name, password_hash, theme (`dark` padrão, `light`), opening_balance_cents (0), avatar, avatar_mime, created_at |
| sessions | token_hash (único), user_id, expires_at |
| custom_banks | user_id, name, color, logo, logo_mime |
| cards | user_id, bank_slug ou custom_bank_id (exatamente um), nickname, tier (`standard`, `black`), closing_day, due_day (1 a 31), archived |
| category_rules | user_id, normalized_name, category; único (user_id, normalized_name) |
| expenses | user_id, card_id (nulo = Pix), description, category, amount_cents (> 0), date, group_id (UUID), installment_number, installment_count |
| incomes | user_id, kind (`salary`, `transfer`, `other`), description, amount_cents (> 0), date |
| invoice_payments | card_id, payer_id, amount_cents (> 0), date |
| partner_invites | user_id, code_hash (único), expires_at, used_at |
| partnerships | user_a_id, user_b_id, created_at, ended_at |

Índices em (user_id, date) de expenses e incomes, e em card_id e payer_id de invoice_payments.

---

### Task 1: Base do backend

**Files:** Create: `.gitignore`, `backend/requirements*.txt`, `backend/app/{main,config,db,models}.py`, `backend/alembic/`, `backend/tests/{conftest,test_health,test_config}.py`

**Interfaces:**
- Produces: `Settings(database_url, cookie_secure: bool, allowed_origins: list[str])`; `normalize_db_url(url: str) -> str`; `get_db()`; modelos do esquema; `create_app() -> FastAPI`; fixtures `db`, `client` e `make_client()` (clientes com cookies separados no mesmo banco).

- [ ] **Step 1:** `git init`; `.gitignore` cobre `.env`, `.venv`, `node_modules`, `dist`, `*.db`, `__pycache__`. Criar a venv e instalar dependências com versões fixadas.
- [ ] **Step 2: Testes**

```python
def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}

def test_neon_url_uses_psycopg():
    assert normalize_db_url("postgresql://u:p@h/db?sslmode=require") == "postgresql+psycopg://u:p@h/db?sslmode=require"

def test_migration_matches_models(tmp_path):
    # alembic upgrade head em SQLite novo; compare_metadata deve ser vazio
    assert diff == []
```

- [ ] **Step 3:** `pytest -v`: FAIL.
- [ ] **Step 4:** Implementar. No PostgreSQL usar `pool_pre_ping=True` (o Neon suspende) e `prepare_threshold=None` (pooler). No SQLite ativar `PRAGMA foreign_keys=ON`. Gerar a migração `initial`.
- [ ] **Step 5:** `pytest -v`: PASS. Commit `feat: base do backend`.

### Task 2: Usuário, senha e sessão

**Files:** Create: `backend/app/{security,deps}.py`, `backend/app/routers/auth.py`, `backend/tests/test_auth.py`; Modify: `backend/app/main.py`, `backend/tests/conftest.py`

**Interfaces:**
- Produces: `current_user(...) -> User`; `POST /api/auth/register {username, display_name, password}` (201 e já autentica), `POST /api/auth/login`, `POST /api/auth/logout` (204), `GET /api/auth/me` → `{id, username, display_name, theme, opening_balance_cents, has_avatar}`; fixture `auth_client`; `make_user(username) -> TestClient`.

- [ ] **Step 1: Testes** (asserções principais)

```python
def test_register_sets_httponly_cookie(client): # 201; "HttpOnly" e "SameSite=lax" em set-cookie
def test_username_is_case_insensitive(client):  # registrar "Joao"; registrar "joao" -> 409; login "JOAO" -> 200
def test_short_password_rejected(client):       # 7 caracteres -> 422; 8 -> 201
def test_wrong_user_and_wrong_password_same_response(client): # ambos 401 e mesmo detail
def test_sixth_failed_login_blocked(client):    # 5 falhas 401, a sexta 429
def test_logout_invalidates_token(client):      # reutilizar o cookie antigo -> 401
def test_foreign_origin_rejected(auth_client):  # POST com Origin: https://evil.example -> 403
```

- [ ] **Step 2:** `pytest tests/test_auth.py -v`: FAIL.
- [ ] **Step 3:** Implementar. Argon2; token `secrets.token_urlsafe(32)`, só o SHA-256 no banco; cookie `fincontrol_session`, 30 dias, `Secure` conforme `cookie_secure`. Limite em memória por usuário + IP, janela de 15 minutos. Métodos que alteram dados exigem que `Origin`, quando presente, seja a própria origem ou esteja em `allowed_origins`.
- [ ] **Step 4:** PASS. Commit `feat: autenticacao`.

### Task 3: Perfil, tema e foto

**Files:** Create: `backend/app/images.py`, `backend/app/routers/profile.py`, `backend/tests/test_profile.py`; Modify: `backend/app/main.py`

**Interfaces:**
- Produces: `process_image(data: bytes, max_side: int) -> tuple[bytes, str]` (WebP); `PATCH /api/profile {display_name?, theme?, opening_balance_cents?}`; `PUT /api/profile/avatar` (campo `file`); `GET /api/profile/avatar`; `DELETE /api/profile/avatar`.

- [ ] **Step 1: Testes**

```python
def test_avatar_resized_to_webp(auth_client):  # PNG 1000x500 -> image/webp, maior lado 512
def test_svg_and_fake_png_rejected(auth_client): # ambos 422
def test_over_2mb_rejected(auth_client):       # 413
def test_theme_persists(auth_client):          # PATCH light; /auth/me retorna light; "blue" -> 422
```

- [ ] **Step 2:** FAIL. **Step 3:** Implementar com Pillow: aceitar PNG, JPEG e WebP, corrigir orientação, descartar metadados, recusar acima de 25 megapixels. **Step 4:** PASS. Commit `feat: perfil`.

### Task 4: Regras puras de datas e dinheiro

**Files:** Create: `backend/app/{clock,domain}.py`, `backend/tests/test_domain.py`

**Interfaces:**
- Produces:
  - `today(now: datetime | None = None) -> date`
  - `add_months(d: date, n: int) -> date`
  - `split_installments(total_cents: int, count: int) -> list[int]`
  - `closing_date_for(purchase: date, closing_day: int) -> date`
  - `due_date_for(closing: date, due_day: int) -> date`
  - `allocate_payments(invoices: dict[date, int], paid_cents: int) -> dict[date, int]`
  - `normalize_name(text: str) -> str`

- [ ] **Step 1: Testes**

```python
def test_today_uses_sao_paulo():
    assert today(datetime(2027, 1, 1, 1, 0, tzinfo=UTC)) == date(2026, 12, 31)

def test_add_months_clamps():
    assert add_months(date(2027, 1, 31), 1) == date(2027, 2, 28)

def test_split_keeps_total():
    assert split_installments(10000, 3) == [3334, 3333, 3333]

def test_closing_date():
    assert closing_date_for(date(2026, 12, 10), 10) == date(2026, 12, 10)
    assert closing_date_for(date(2026, 12, 11), 10) == date(2027, 1, 10)
    assert closing_date_for(date(2027, 2, 28), 31) == date(2027, 2, 28)

def test_due_date_is_first_after_closing():
    assert due_date_for(date(2026, 12, 10), 17) == date(2026, 12, 17)
    assert due_date_for(date(2026, 12, 28), 5) == date(2027, 1, 5)

def test_payments_cover_oldest_first():
    a, b = date(2026, 12, 10), date(2027, 1, 10)
    assert allocate_payments({b: 3000, a: 5000}, 6000) == {a: 0, b: 2000}

def test_normalize():
    assert normalize_name("  Pão   de AÇÚCAR ") == "pao de acucar"
```

- [ ] **Step 2:** FAIL. **Step 3:** Implementar; os centavos que sobram vão nas primeiras parcelas. **Step 4:** PASS. Commit `feat: regras de datas e valores`.

### Task 5: Bancos e cartões

**Files:** Create: `backend/app/catalog.py`, `backend/app/routers/cards.py`, `backend/tests/test_cards.py`; Modify: `backend/app/main.py`

**Interfaces:**
- Consumes: `process_image`, `current_user`.
- Produces: `BANKS: dict[str, Bank(slug, name, color, logo_url)]`; `CATEGORIES: dict[str, str]` com alimentacao, mercado, transporte, moradia, saude, lazer, educacao, compras, assinaturas, outros; `GET /api/banks`, `POST /api/banks` (multipart `name`, `color`, `logo`), `GET /api/banks/{id}/logo`, `GET /api/categories`; `GET|POST /api/cards`, `PATCH|DELETE /api/cards/{id}`. Card: `{id, nickname, tier, closing_day, due_day, bank: {name, color, logo_url}}`.

Bancos iniciais: Nubank, Inter, Itaú, Bradesco, Santander, Banco do Brasil, Caixa, C6 Bank, PicPay, Mercado Pago, BTG Pactual, Neon.

- [ ] **Step 1: Testes**

```python
def test_create_black_card(auth_client):       # inter + black -> 201, bank.name == "Inter"
def test_invalid_tier_or_day(auth_client):     # "gold" -> 422; closing_day 32 -> 422
def test_custom_bank_with_logo(auth_client):   # cartão usa cor e logo enviados; cor "red" -> 422
def test_no_card_limit(auth_client):           # criar 30, listar 30
def test_other_user_gets_404(make_user):       # GET logo, PATCH e DELETE do outro -> 404
```

- [ ] **Step 2:** FAIL. **Step 3:** Implementar; DELETE arquiva, preservando o histórico, e cartões arquivados somem da lista. **Step 4:** PASS. Commit `feat: bancos e cartoes`.

### Task 6: Gastos e tipo automático

**Files:** Create: `backend/app/routers/expenses.py`, `backend/tests/test_expenses.py`; Modify: `backend/app/main.py`

**Interfaces:**
- Consumes: `split_installments`, `add_months`, `normalize_name`, `today`, `CATEGORIES`.
- Produces: `POST /api/expenses {description, amount_cents, date, card_id|null, category?, installments=1}` → lista criada; `GET /api/expenses?month=YYYY-MM&category=&card_id=&pix=&search=&page=` → `{items, total_count, total_cents}`, 50 por página, data decrescente; `PATCH|DELETE /api/expenses/{id}`; `GET /api/category-rules`, `GET /api/category-rules/match?name=` → `{category|null}`, `PATCH /api/category-rules/{id} {category}`.

Regras: sem regra para o nome, `category` é obrigatória e cria a regra. Com regra, a categoria enviada é ignorada. Editar a regra vale para os próximos lançamentos, não para o histórico. Compra com data futura é recusada; só parcelas ficam no futuro. No Pix, `installments` deve ser 1. Excluir uma parcela exclui a compra inteira. Em compra parcelada, PATCH aceita só descrição e categoria e altera o grupo; valor e data exigem excluir e relançar.

- [ ] **Step 1: Testes**

```python
def test_uber_becomes_transport_forever(auth_client):
    # "Uber" + transporte; depois "  UBER " + lazer -> category == "transporte"
def test_unknown_name_requires_category(auth_client):   # 422
def test_rule_edit_affects_only_next(auth_client):      # antigo transporte, novo lazer
def test_rules_are_per_user(make_user):                 # match do outro usuário -> null
def test_installments(auth_client, card):               # 10000 em 3 -> 3334, 3333, 3333 em meses seguidos
def test_delete_installment_removes_purchase(auth_client, card)
def test_pix_installments_future_zero_rejected(auth_client): # cada caso -> 422
def test_other_users_card_rejected(make_user):          # 404
def test_filters_and_total(auth_client, card):          # mês + pix retorna só os esperados e a soma certa
```

- [ ] **Step 2:** FAIL. **Step 3:** Implementar. **Step 4:** PASS. Commit `feat: gastos`.

### Task 7: Entradas e pagamento de fatura

**Files:** Create: `backend/app/ledger.py`, `backend/app/routers/{incomes,payments}.py`, `backend/tests/{test_incomes,test_payments}.py`; Modify: `backend/app/main.py`, `backend/app/routers/{expenses,cards}.py`

**Interfaces:**
- Produces: `card_debt(db, card_id: int) -> int`; `available(db, user: User) -> int`; `open_invoices(db, card: Card) -> list[Invoice(closing_date, due_date, remaining_cents)]`; `GET|POST /api/incomes`, `PATCH|DELETE /api/incomes/{id}`; `POST /api/cards/{id}/payments {amount_cents, date}`, `GET /api/cards/{id}/payments`, `DELETE /api/payments/{id}` (só quem pagou).

Antecipar é pagar antes do fechamento: mesma operação, quita primeiro a fatura mais antiga e depois as próximas.

- [ ] **Step 1: Testes**

```python
def test_acceptance_example(auth_client, db, user, card):
    # entrada 300000, pix 80000, cartão 50000
    assert (available(db, user), card_debt(db, card.id)) == (220000, 50000)
    # pagar 50000
    assert (available(db, user), card_debt(db, card.id)) == (170000, 0)
def test_partial_advance(auth_client, card):            # dívida 50000, paga 20000 -> 30000
def test_payment_above_debt_rejected(auth_client, card): # 409
def test_cannot_shrink_paid_expense(auth_client, card):  # fatura paga: DELETE, PATCH menor e troca de cartão -> 409
def test_cannot_delete_card_with_debt(auth_client, card): # 409; após quitar -> 204
def test_future_income_and_payment_rejected(auth_client, card): # 422
```

- [ ] **Step 2:** FAIL. **Step 3:** Implementar; bloquear a linha do cartão com `with_for_update()` antes de verificar a dívida. Mensagem do 409: "Esta fatura já foi paga. Remova o pagamento antes de alterar o gasto." **Step 4:** `pytest -v`: PASS. Commit `feat: entradas e faturas`.

### Task 8: Parceiro

**Files:** Create: `backend/app/routers/partner.py`, `backend/tests/test_partner.py`; Modify: `backend/app/{main,deps}.py`, `backend/app/routers/{cards,expenses,incomes,payments}.py`

**Interfaces:**
- Produces: `active_partner(db, user) -> User | None`; `view_owner(view: Literal["me","partner"] = "me") -> User`, usado só em GETs de cards, expenses, incomes e payments (403 sem vínculo); `POST /api/partner/invite` → `{code, expires_at}`; `POST /api/partner/accept {code}`; `GET /api/partner` → `{partner: {id, display_name, has_avatar} | null}`; `GET /api/partner/avatar`; `DELETE /api/partner`.

- [ ] **Step 1: Testes**

```python
def test_invite_links_both(make_user)
def test_code_single_use_expired_or_own_rejected(make_user) # 404, 404, 409
def test_only_one_partner(make_user):            # terceiro aceita -> 409
def test_partner_reads_but_cannot_edit(make_user): # GET ?view=partner 200; PATCH do gasto alheio 404
def test_partner_pays_my_invoice(make_user):     # minha dívida cai; meu disponível igual; o do parceiro cai
def test_unlink_ends_access_keeps_payment(make_user): # GET 403; novo pagamento 404; dívida segue reduzida
```

- [ ] **Step 2:** FAIL. **Step 3:** Implementar; código de 10 caracteres sem ambíguos, válido por 24 horas, guardado como hash. Payments aceita cartão próprio ou do parceiro ativo e informa `payer_name`. Logo de banco próprio também fica legível ao parceiro ativo. **Step 4:** PASS. Commit `feat: parceiro`.

### Task 9: API do dashboard

**Files:** Create: `backend/app/routers/dashboard.py`, `backend/tests/test_dashboard.py`; Modify: `backend/app/{ledger,main}.py`

**Interfaces:**
- Produces: `GET /api/dashboard?view=` →

```json
{"month": "2026-12", "spent_cents": 0, "available_cents": 0, "open_invoices_cents": 0,
 "total_cents": 0, "previous_spent_cents": 0, "saved_cents": 0,
 "cards": [{"card": {}, "debt_cents": 0, "next_invoice": {"closing_date": "", "due_date": "", "remaining_cents": 0}}],
 "flow": [{"month": "2026-07", "in_cents": 0, "out_cents": 0}],
 "by_category": [{"category": "transporte", "amount_cents": 0}],
 "upcoming": [{"card_id": 1, "due_date": "", "remaining_cents": 0}]}
```

`flow` cobre 6 meses, inclusive vazios; saída = Pix + pagamentos feitos, o que de fato saiu da conta. `saved_cents` = entradas − saídas do mês. `next_invoice` é a mais antiga não quitada, ou nulo.

- [ ] **Step 1: Testes**

```python
def test_dashboard_acceptance(auth_client, card):
    # antes de pagar: spent 130000, available 220000, total 170000
    # depois de pagar 50000: spent 130000, available 170000, total 170000
def test_empty_account(auth_client):         # zeros, listas vazias, flow com 6 meses
def test_debt_gives_negative_total(auth_client, card)
def test_flow_does_not_double_count_card(auth_client, card) # compra 50000 paga 50000 -> out 50000
def test_partner_view(make_user)
```

- [ ] **Step 2:** FAIL. **Step 3:** Implementar com consultas agregadas, sem consulta por gasto. **Step 4:** PASS. Commit `feat: api do dashboard`.

### Task 10: Base do frontend

**Files:** Create: `frontend/` (Vite), `index.html`, `src/{main,App}.jsx`, `src/lib/{api,money}.js`, `src/context/*`, `src/components/{Layout,PageFade}.jsx`, `src/components/ui/{Button,Panel,Field,Modal,StatCard,Toast}.jsx`, `src/pages/{Login,Register}.jsx`, `src/styles/{tokens,base}.css`; Test: `src/lib/money.test.js`, `src/App.test.jsx`

**Interfaces:**
- Produces: `parseBRL(text) -> number | null`; `formatBRL(cents) -> string`; `api.get/post/patch/put/del(path, body)`, que lança `ApiError(status, message)`; `useAuth() -> {user, login, register, logout, refresh}`; `useTheme() -> {theme, setTheme}`; rotas `/`, `/gastos`, `/entradas`, `/cartoes`, `/parceiro`, `/perfil`, `/entrar`, `/cadastro`.

- [ ] **Step 1:** Ler a skill `frontend-design`. Criar o projeto e o proxy de `/api` para `http://localhost:8000`.
- [ ] **Step 2: Testes**

```js
expect(parseBRL("1.234,56")).toBe(123456)
expect(parseBRL("1234,5")).toBe(123450)
expect(parseBRL("R$ 50")).toBe(5000)
for (const t of ["", "abc", "-5", "1,234"]) expect(parseBRL(t)).toBeNull()
expect(formatBRL(-123456).replace(/\s/g, " ")).toBe("-R$ 1.234,56")
// App: sem sessão, "/" mostra o formulário de entrada; 401 da API volta para /entrar
```

- [ ] **Step 3:** `npx vitest run`: FAIL.
- [ ] **Step 4:** Implementar. Tokens CSS: `--bg`, `--surface`, `--text`, `--muted`, `--accent` (azul), `--expense` (vermelho), `--income` (verde), em `[data-theme="dark"]` (padrão) e `[data-theme="light"]`, contraste mínimo 4.5:1. Tema aplicado antes da renderização para não piscar. `PageFade` por rota, 200 ms, sem animação com `prefers-reduced-motion`. Botões de envio desabilitados durante a requisição. Navegação lateral no desktop, inferior no celular. No `index.html`:

```html
<!-- Icone da pagina: coloque o arquivo em frontend/public/ e descomente a linha abaixo -->
<!-- <link rel="icon" type="image/png" href="/favicon.png" /> -->
```

- [ ] **Step 5:** `npx vitest run && npm run build`: PASS. Commit `feat: base do frontend`.

### Task 11: Tela de cartões e logos

**Files:** Create: `src/pages/Cards.jsx`, `src/components/{BankCard,CardForm,PaymentForm}.jsx`, `public/banks/*`, `public/banks/SOURCES.md`; Test: `src/components/BankCard.test.jsx`; Modify: `backend/app/catalog.py`

**Interfaces:**
- Produces: `<BankCard card debtCents nextInvoice onPay />`; `<PaymentForm card debtCents onDone />`.

- [ ] **Step 1:** Obter o logo e a cor oficiais dos 12 bancos em páginas de marca dos próprios bancos ou, na falta, no Wikimedia Commons. Registrar a origem em `SOURCES.md`. Nunca redesenhar um logo: sem arquivo oficial, o cartão mostra o nome do banco, e o item é informado ao usuário.
- [ ] **Step 2: Testes:** cartão `black` tem `data-tier="black"` e o padrão, `"standard"`; logo tem `alt` com o nome do banco; erro ao carregar o logo mostra o nome; dívida 123456 aparece como `R$ 1.234,56`.
- [ ] **Step 3:** FAIL. **Step 4:** Implementar. Padrão: fundo na cor do banco, com texto claro ou escuro conforme o contraste. Black: fundo preto fosco, com a cor do banco só em detalhe. O pagamento oferece "Pagar tudo" ou valor livre. **Step 5:** PASS. Commit `feat: cartoes na interface`.

### Task 12: Telas de gastos e entradas

**Files:** Create: `src/pages/{Expenses,Incomes}.jsx`, `src/components/{ExpenseForm,IncomeForm,CategoryRules}.jsx`; Test: `src/components/ExpenseForm.test.jsx`

**Interfaces:**
- Consumes: rotas das Tarefas 6 e 7, `<PaymentForm>`, `parseBRL`.

- [ ] **Step 1: Testes:** digitar "uber" com regra existente seleciona Transporte e bloqueia o campo, com o texto "Definido pela regra de uber"; nome novo exige tipo; Pix esconde parcelas; valor inválido mostra erro e não envia; resposta atrasada de um nome anterior não sobrescreve a atual.
- [ ] **Step 2:** FAIL. **Step 3:** Implementar. Tabela com data, descrição, tipo, cartão ou Pix, parcela e valor em vermelho com sinal; filtros; vira lista no celular. Entradas pergunta primeiro "Dinheiro recebido" ou "Pagamento de fatura". Exclusão pede confirmação e avisa quando apaga todas as parcelas. **Step 4:** PASS. Commit `feat: gastos e entradas na interface`.

### Task 13: Tela do dashboard

**Files:** Create: `src/pages/Dashboard.jsx`, `src/components/{FlowChart,CategoryBreakdown,UpcomingInvoices}.jsx`; Test: `src/pages/Dashboard.test.jsx`

- [ ] **Step 1:** Ler a skill `dataviz`.
- [ ] **Step 2: Testes:** os 3 cards mostram Gasto no mês, Disponível e Total com os valores do exemplo de aceite; Total negativo mostra "Você deve mais do que tem disponível"; conta vazia mostra orientação para o primeiro lançamento; mês anterior zero não mostra porcentagem.
- [ ] **Step 3:** FAIL. **Step 4:** Implementar. O card Total traz a legenda "Disponível menos faturas em aberto". Gráfico com entradas em verde, saídas em vermelho, legenda e valores ao passar o mouse. **Step 5:** PASS. Commit `feat: dashboard`.

### Task 14: Telas de parceiro e perfil

**Files:** Create: `src/pages/{Partner,Profile}.jsx`; Test: `src/pages/Partner.test.jsx`

- [ ] **Step 1: Testes:** sem vínculo mostra gerar e inserir código; com vínculo mostra o dashboard do parceiro sem botões de editar ou excluir, com "Registrar que paguei"; desfazer pede confirmação.
- [ ] **Step 2:** FAIL. **Step 3:** Implementar. Perfil: foto, nome, saldo inicial, tema, regras de tipo automático (`CategoryRules`) e sair. **Step 4:** PASS. Commit `feat: parceiro e perfil na interface`.

### Task 15: Publicação e verificação final

**Files:** Create: `build.sh`, `start.sh`, `render.yaml`, `.env.example`, `.gitattributes`, `README.md`, `backend/tests/test_static.py`; Modify: `backend/app/main.py`

- [ ] **Step 1: Testes**

```python
def test_spa_route_returns_index(static_client):   # GET /gastos -> 200, HTML
def test_unknown_api_is_json_404(static_client):   # GET /api/nada -> 404 JSON, não HTML
def test_path_traversal_blocked(static_client):    # /..%2f.env não devolve o arquivo
def test_security_headers(static_client):          # X-Content-Type-Options, X-Frame-Options, Referrer-Policy
```

- [ ] **Step 2:** FAIL. **Step 3:** Implementar. `build.sh`: `npm ci`, build e `pip install`. `start.sh`: `alembic upgrade head`, depois `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'`. `render.yaml`: serviço web Python gratuito, `healthCheckPath: /api/health`, `PYTHON_VERSION`, `NODE_VERSION`, `COOKIE_SECURE=true`, `DATABASE_URL` com `sync: false`. `.gitattributes`: `*.sh text eol=lf`. README: rodar localmente, criar o banco no Neon, publicar no Render, trocar o ícone e aplicar prompts do React Bits em `components/ui`.
- [ ] **Step 4:** `pytest -v`, `npx vitest run`, `npm run build`: PASS.
- [ ] **Step 5:** Rodar o app compilado e percorrer no navegador, em 1280 px e 375 px, nos dois temas: cadastro, cartão padrão e black, Uber duas vezes, exemplo de aceite, antecipação, parceiro. Conferir console sem erros e buscar emojis no código.
- [ ] **Step 6:** Commit `feat: publicacao`. O teste no PostgreSQL real depende de o usuário fornecer um banco Neon: rodar migração e testes com `TEST_DATABASE_URL`, ou informar que ficou pendente.
