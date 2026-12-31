# Data Pilot — Painel de vendas com conversa em linguagem natural

O **Data Pilot** é uma aplicação em Python que organiza uma base de vendas, calcula indicadores em um painel Streamlit e permite fazer perguntas em português para um agente conectado ao OpenRouter.

A regra central do projeto é simples: **o Python calcula, a IA só explica**. O modelo de linguagem não recebe a planilha inteira nem inventa números; ele escolhe uma ferramenta, o Python executa a função correspondente e devolve o resultado para o modelo formular a resposta.

![Painel de vendas do Data Pilot](assets/dashboard.png)

## O que o projeto faz

- Limpa e padroniza a base de vendas com pandas.
- Calcula receita total, pedidos concluídos, unidades vendidas, clientes únicos, ticket médio, receita média por cliente e taxa de cancelamento.
- Permite filtrar o painel por categoria.
- Mostra a receita mensal em gráfico Plotly.
- Mostra as cinco cidades com maior receita.
- Compara receita, pedidos, clientes e ticket médio por categoria.
- Oferece um chat em português com chamada de ferramentas pelo OpenRouter.
- Exibe, no chat, qual ferramenta foi executada e qual resultado o Python retornou.

## Dados

Os dados vêm do arquivo `data/sales.csv`, fornecido no repositório base do desafio. A base possui 500 pedidos de 2025, com produto, categoria, cliente, cidade, canal, quantidade, preço unitário e status.

O ETL:

1. remove registros duplicados;
2. remove espaços extras dos textos;
3. converte datas, quantidade e preço para tipos adequados;
4. padroniza status como `concluido` e `cancelado`, independentemente de maiúsculas e acentos;
5. cria a coluna `receita`, calculada por `quantidade * preco_unitario`;
6. cria a coluna `mes` para agregações mensais;
7. salva `data_processed/sales_clean.csv` com `;` como separador e vírgula como separador decimal.

Todas as métricas financeiras consideram somente pedidos concluídos. A taxa de cancelamento usa todos os pedidos como denominador.

## Principais resultados da base

| Indicador | Resultado |
|---|---:|
| Receita total concluída | R$ 653.416,96 |
| Pedidos concluídos | 295 |
| Unidades vendidas | 890 |
| Clientes únicos | 94 |
| Ticket médio | R$ 2.214,97 |
| Receita média por cliente | R$ 6.951,24 |
| Taxa de cancelamento | 41,00% |

A categoria com maior receita foi **Acessórios**, com R$ 149.505,11. A cidade com maior receita foi **Porto Alegre**, com R$ 74.048,64.

## Melhorias implementadas

Além do painel e do chat, foram implementadas as quatro evoluções sugeridas:

1. **Métrica nova:** receita média por cliente.
2. **Gráfico novo:** ranking das cinco cidades com maior receita.
3. **Intenção nova com parâmetro:** consulta de vendas em um período de datas, com filtro opcional por categoria.
4. **Portfólio:** README completo, testes automatizados e imagens de prévia do painel e do chat geradas a partir dos resultados calculados.

## Ferramentas disponíveis para o modelo

| Ferramenta | Uso |
|---|---|
| `resumo_vendas` | Receita, pedidos, clientes, ticket médio, receita por cliente e cancelamento |
| `receita_mensal` | Receita concluída agrupada por mês |
| `receita_por_categoria` | Comparação entre categorias |
| `top_cidades` | Ranking de cidades por receita |
| `receita_no_periodo` | Resumo entre duas datas, com categoria opcional |
| `taxa_cancelamento` | Percentual de pedidos cancelados |

Cada ferramenta é descrita com nome, descrição e parâmetros em `src/tools.py`. Descrições claras são importantes porque é a partir delas que o modelo decide qual função chamar.

## Estrutura do projeto

```text
.
├── assets/
│   ├── chat.png
│   └── dashboard.png
├── data/
│   └── sales.csv
├── data_processed/
│   └── sales_clean.csv
├── src/
│   ├── __init__.py
│   ├── app.py
│   ├── llm.py
│   ├── metrics.py
│   ├── preprocess.py
│   └── tools.py
├── tests/
│   ├── test_metrics.py
│   └── test_tools.py
├── .env.example
├── .gitignore
├── pyproject.toml
├── README.md
└── requirements.txt
```

## Como instalar e executar

Requer Python 3.11 ou superior.

### 1. Crie e ative um ambiente virtual

No Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

No Linux ou macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Instale as dependências

```bash
pip install -r requirements.txt
```

### 3. Prepare os dados

```bash
python -m src.preprocess
```

### 4. Configure o OpenRouter

Copie `.env.example` para `.env`:

```powershell
Copy-Item .env.example .env
```

No Linux ou macOS:

```bash
cp .env.example .env
```

Edite o `.env` e informe sua chave:

```env
OPENROUTER_API_KEY=sua_chave_aqui
OPENROUTER_MODEL=openrouter/free
```

O arquivo `.env` está no `.gitignore` e não deve ser enviado ao GitHub. Apenas `.env.example` é versionado.

### 5. Rode o aplicativo

```bash
streamlit run src/app.py
```

O painel funciona sem a chave do OpenRouter. A chave é necessária somente para a página **Converse com os dados**.

## Exemplos de perguntas para o chat

- Qual foi a receita total?
- Qual categoria vendeu mais?
- Qual foi o ticket médio de Eletrônicos?
- Quais são as cinco cidades com maior receita?
- Quanto vendemos entre 2025-06-01 e 2025-08-31?
- Qual é a taxa de cancelamento de Móveis?
- Em qual mês tivemos a maior receita?

![Conversa com os dados no Data Pilot](assets/chat.png)

## Testes

Os testes verificam a limpeza da base, a consistência das métricas, o ranking de cidades, o filtro por categoria e a consulta por período.

```bash
python -m unittest discover -s tests -v
```

## Limitações

- O modelo gratuito do OpenRouter possui limites de uso e pode responder com lentidão ou falhar ocasionalmente.
- Ao trocar o modelo, é necessário confirmar se ele suporta chamada de ferramentas.
- A base é uma amostra de 500 pedidos; os resultados descrevem essa base, não uma operação comercial real completa.
