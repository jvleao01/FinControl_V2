# FinControl: design

Aprovado em 2026-12-22. Itens marcados com (proposta) são decisões do Claude aceitas no pacote ou deixadas a cargo de quem constrói.

## Intenção

Site de controle financeiro pessoal com lançamento manual. A pessoa vê quanto gastou, quanto tem, quanto deve e quanto economiza. Uso real, por uma pessoa ou com um parceiro (leitura do Claude, não corrigida).

## Fora do escopo

- Conexão com contas bancárias: decisão do usuário, por risco de erro e dificuldade com APIs.
- Para depois: metas de economia, limite por categoria, contas recorrentes, recuperação de senha por e-mail.

## Restrições

- Backend todo em Python com FastAPI. Banco SQL: PostgreSQL no Neon.
- Frontend em HTML, CSS, JavaScript e React. Node.js só para desenvolver e compilar.
- Publicação no Render. O disco gratuito é apagado a cada reinício, então fotos e logos enviados ficam no banco.
- Nenhum emoji no site.
- Dinheiro nunca em ponto flutuante: centavos inteiros (proposta).

## Abordagens

1. **Um serviço no Render: a FastAPI entrega a API e o React compilado (escolhida, proposta).** Mesma origem, sem CORS, cookie de sessão simples, um só deploy. Em troca, o site também espera o serviço gratuito acordar.
2. Site estático e API separados. A página abre rápido, mas exige CORS e cookies entre domínios, que alguns navegadores bloqueiam.
3. Páginas geradas pelo Python, sem React. Mais simples, mas contraria o pedido e impede o uso do React Bits.

## Regras de dinheiro

- **Disponível** = saldo inicial + entradas − gastos no Pix − pagamentos de fatura feitos pelo usuário. Inclui dinheiro na conta e guardado.
- **Gasto no mês** = gastos com data no mês, no Pix e no cartão. Pagamento de fatura não é gasto.
- **Fatura em aberto** do cartão = gastos no cartão − pagamentos e antecipações, inclusive os feitos pelo parceiro.
- **Total** = Disponível − soma das faturas em aberto. Negativo indica endividamento.
- Exemplo de aceite: entrada de R$ 3.000, Pix de R$ 800, cartão de R$ 500. Gasto 1.300, Disponível 2.200, Total 1.700. Após pagar os 500: Gasto 1.300, Disponível 1.700, Total 1.700.
- Compra parcelada gera uma parcela por mês. Toda parcela ainda não paga conta na dívida; cada uma conta como gasto no seu mês (proposta).
- Pagamento não pode superar a dívida do cartão (proposta).

## Funcionalidades

- **Conta:** cadastro, entrada com usuário e senha, foto de perfil, tema escuro ou claro.
- **Dashboard:** 3 cards (Gasto no mês, Disponível, Total), cartões com faturas, gráfico de entradas e saídas, gastos por categoria, próximas faturas, comparação com o mês anterior.
- **Cartões:** quantidade ilimitada; banco, modelo padrão ou black (visuais diferentes), dia de fechamento e de vencimento. Principais bancos já cadastrados com logo oficial e cor; para outros, o usuário informa nome e cor e envia o logo.
- **Gastos:** tabela com valor, data, tipo e cartão ou Pix; filtros, edição, exclusão e parcelamento.
- **Tipo automático:** a primeira classificação de um nome cria uma regra por usuário. Nos próximos, o tipo é aplicado obrigatoriamente, também no servidor, ignorando maiúsculas, acentos e espaços extras. Só muda editando a regra.
- **Entradas:** salário, recebimento de alguém ou outra. Separado disso, pagamento ou antecipação de fatura.
- **Parceiro (opcional):** um vínculo por vez, por código de convite. Cada um vê os dados do outro sem editar e pode registrar que pagou uma fatura do outro. Esse pagamento reduz a dívida do dono e o Disponível de quem pagou. Qualquer um desfaz o vínculo; o histórico de pagamentos permanece.

## Visual

- Escuro com toques de azul; tema claro opcional. Gastos em vermelho, ganhos em verde, sempre com sinal além da cor.
- Transição fade entre páginas, respeitando a preferência de movimento reduzido.
- Componentes visuais isolados, para serem trocados por versões do React Bits a partir de prompts do usuário.
- Linha pronta e comentada no HTML para o ícone da página.
- Interface em português do Brasil, valores em BRL, utilizável no celular.

## Segurança

Senhas com hash forte, sessão em cookie HttpOnly, limite de tentativas de login, segredos só em variáveis de ambiente. Toda consulta filtra pelo usuário; acesso do parceiro só com vínculo ativo. Uploads validados por conteúdo e tamanho; SVG enviado por usuário é recusado.

## A cargo de quem constrói

Bibliotecas, estrutura de pastas, detalhes das telas e quais bancos entram na lista inicial.
