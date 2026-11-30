#========================== Projeto de Recuperação =============================

# Análise de Gastos Públicos — Viagens a Serviço (Arquitetura Medallion)

Projeto de análise de dados e engenharia analítica em Python e PostgreSQL sobre dados de viagens a serviço, pagamentos, passagens e trechos, estruturado nas camadas **Silver** e **Gold**, com análise exploratória e visual em Jupyter Notebook (`3_analise.ipynb`) e exportação automatizada de relatório em Excel (`exportar_excel.py`).

## Visão Geral

O projeto consolida e analisa informações financeiras e operacionais de viagens públicas para responder a questões de gestão e transparência, cobrindo:

* **Viagem com maior volume de diárias e composição de custos** (`id_viagem`, órgão superior, destinos, diárias, passagens e valor total).
* **Distribuição e participação percentual por tipo de pagamento** sobre o volume financeiro registrado.
* **Gastos totais, custos médios e quilometragem/trechos por meio de transporte**.
* **Comparativo por status de urgência** (`viagem_urgente`), avaliando quantidade de viagens, custo médio e duração média em dias.
* **Devoluções por órgão superior**, identificando valores devolvidos e recorrência.
* **Camada Gold (`vw_gold_resumo_viagens` e `gold_consolidado_orgao`)**, reunindo visão detalhada por viagem e consolidação gerencial por órgão superior.

## Estrutura do Projeto

* **`config.py`**: configuração da conexão com o PostgreSQL (`POSTGRES_CONFIG` e `DB_NAME`).
* **`3_analise.ipynb`**: notebook com consultas SQL via SQLAlchemy/pandas, padronização monetária em Real (`R$ 1.234,56`), remoção de zeros à esquerda em identificadores textuais (`id_viagem`), gráficos configurados com `matplotlib` (`FuncFormatter` e `MaxNLocator`) e criação/atualização da camada Gold.
* **`exportar_excel.py`**: script independente que conecta ao PostgreSQL via `config.py`, executa as consultas analíticas e da camada Gold e gera o arquivo `relatorio_gastos_publicos_gold.xlsx` em múltiplas abas, com cabeçalho congelado, auto-filtro, remoção de zeros à esquerda em `id_viagem` e formatação numérica em Reais (`R$ #,##0.00`).
* **`requirements.txt`**: lista de dependências Python do projeto.

## Padronizações Aplicadas

* **Formatação em Real (`R$`)**: exibição em `R$ 1.234,56` nas consultas/tabelas e nos eixos/rótulos dos gráficos, preservando valores numéricos nas células do Excel para cálculos.
* **Qualidade Visual e de Dados**: prevenção de sobreposição de rótulos e ticks nos gráficos, ajuste de margens nos eixos, formatação limpa sem quebra de linha indesejada no símbolo `R$` e remoção de zeros à esquerda em códigos como `id_viagem`.

## Instruções de Execução

### 1. Pré-requisitos
* **PostgreSQL** instalado e em execução, contendo as tabelas da camada Silver (`silver_viagem`, `silver_pagamento`, `silver_passagem`, `silver_trecho`).
* **Python 3.10+** instalado na máquina.

### 2. Ambiente Virtual e Dependências
No terminal, acesse a pasta raiz do projeto, crie e ative o ambiente virtual (`.venv`) e instale as dependências:

```bash
cd caminho/para/Projeto-Recuperacao-Modulo1-Luan_Tcharllies-Analise_de_Gastos_Publicos
python -m venv .venv
Windows (PowerShell):

PowerShell
.venv\Scripts\Activate.ps1
Linux / macOS:

Bash
source .venv/bin/activate
Instale os pacotes necessários e, se adicionar novas bibliotecas, atualize o requirements.txt:

Bash
pip install -r requirements.txt
(Caso instale algum pacote novo durante o desenvolvimento, atualize o arquivo com pip freeze > requirements.txt.)

3. Configuração do Banco de Dados
Verifique se o arquivo config.py está configurado com os dados corretos do seu PostgreSQL (host, port, user, password e nome do banco).

4. Execução da Análise e Camada Gold (3_analise.ipynb)
Abra o 3_analise.ipynb no VS Code ou Jupyter Lab utilizando o kernel do ambiente .venv.

Execute a célula inicial de conexão com o PostgreSQL para validar o acesso às tabelas silver_*.

Execute as células das consultas analíticas para visualizar as tabelas formatadas em R$ e os gráficos.

Execute a célula da camada Gold para criar/atualizar a view vw_gold_resumo_viagens e a tabela gold_consolidado_orgao.

5. Geração do Relatório em Excel (exportar_excel.py)
Com o .venv ativo no terminal e a camada Gold atualizada no banco, execute:

Bash
python exportar_excel.py
O script criará o arquivo relatorio_gastos_publicos_gold.xlsx no diretório do projeto com as abas correspondentes às consultas e à consolidação por órgão superior.

6. Versionamento e Envio ao GitHub
Após validar o notebook e a planilha gerada:

Bash
git status
git add .
git commit -m "Finaliza analise Gold, exportacao em Excel e atualizacao do projeto"
git push origin main
(Certifique-se de que arquivos locais sensíveis ou credenciais não sejam versionados caso não estejam no .gitignore.)


---

Se quiser incluir na seção de **Instruções de Execução** o comando para subir os dados brutos/Silver caso exista um script de ingestão anterior (como `1_ingestao.py` ou `2_tratamento.py`), me diga os nomes dos arquivos que eu adiciono na ordem exata.