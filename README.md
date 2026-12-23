# FinControl

Controle financeiro pessoal com lançamento manual: gastos, entradas, cartões, faturas e parceiro opcional.

Backend em FastAPI, site em React e banco PostgreSQL (Neon). Um único serviço entrega a API e o site.

## Rodar no computador

Precisa de Python 3.14 e Node 26. Na primeira vez, no PowerShell, a partir da pasta do projeto:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m alembic upgrade head
cd ..\frontend
npm install
```

Depois, deixe dois terminais abertos:

```powershell
# Terminal 1
cd backend
.venv\Scripts\python -m uvicorn app.main:app --reload

# Terminal 2
cd frontend
npm run dev
```

Abra http://localhost:5173. Os dados ficam em `backend/fincontrol.db`.

## Testes

```powershell
cd backend; .venv\Scripts\python -m pytest
cd frontend; npm test
```

## Publicar

1. **GitHub:** envie este projeto para um repositório.
2. **Neon:** crie um projeto em https://neon.tech, na região AWS US East 1 (N. Virginia), a mesma do `render.yaml`, e copie a connection string.
3. **Render:** em https://render.com, escolha New, Blueprint, e selecione o repositório. O `render.yaml` configura o serviço.
4. Quando o Render pedir `DATABASE_URL`, cole a connection string do Neon.

As tabelas são criadas a cada início, se faltarem. No plano gratuito, o serviço dorme sem uso e o primeiro acesso demora.

Nunca envie o arquivo `.env` nem a connection string para o GitHub.

## Personalizar

- **Ícone da página:** coloque o arquivo em `frontend/public/` e descomente a linha indicada em `frontend/index.html`.
- **React Bits:** as peças visuais ficam em `frontend/src/components/ui/`. Troque o conteúdo de um arquivo mantendo as mesmas props, e todas as telas acompanham.
- **Cores dos temas:** `frontend/src/styles/tokens.css`.
- **Bancos e tipos de gasto:** `backend/app/catalog.py`. O logo do banco vai em `frontend/public/banks/`.

## Como os valores são calculados

- **Disponível:** saldo inicial + entradas − gastos no Pix − faturas que você pagou.
- **Total:** Disponível − faturas em aberto, incluindo todas as parcelas futuras.
- **Gasto no mês:** compras do mês no Pix e no cartão. Pagar a fatura não conta como novo gasto.
