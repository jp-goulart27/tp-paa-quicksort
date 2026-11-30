# Estudo Comparativo de Versões do Quicksort

Trabalho Prático de Projeto e Análise de Algoritmos (PAA) — Implementação e análise empírica das versões tradicional, híbrida e híbrida com mediana de três do Quicksort.

## Compilação e Execução

Requisitos: `gcc` e `make` (e Python 3 com `matplotlib` para os gráficos).

```bash
make                 # compila o executável quicksort_exp
./quicksort_exp      # roda calibração de M + experimentos (30 repetições por padrão)
./quicksort_exp 50   # opcional: outro número de repetições (mínimo 5)
make maquina         # salva as informações do ambiente em resultados/maquina.txt
make graficos        # gera gráficos e tabelas LaTeX a partir dos CSVs
```

Para os gráficos, se o `matplotlib` não estiver instalado:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
make graficos PYTHON=.venv/bin/python
```

## Estrutura

- `src/quicksort.c` — versões (a) tradicional, (b) híbrida e (c) híbrida com mediana de três. Pivô de (a) e (b): último elemento (particionamento de Lomuto). Convenção de métricas: cada comparação entre elementos conta 1; cada troca conta 3 movimentações; no Insertion Sort, cada atribuição de elemento conta 1.
- `src/gerador.c` — geração das massas de teste (aleatório, ordenado, inverso, muitos repetidos e pior caso da versão tradicional), com sementes fixas para reprodutibilidade.
- `src/main.c` — Etapa 1: calibração de M ∈ {5, 10, 20, 30, 50} em vetores aleatórios com N = 20.000 e sementes próprias. Etapa 2: comparação das três versões para N ∈ {1.000, 5.000, 10.000, 50.000}. Cada versão recebe uma cópia idêntica do vetor; o tempo mede apenas a ordenação; toda saída é verificada e as falhas vão para `resultados/falhas.log`.
- `scripts/` — coleta de informações da máquina e geração de gráficos e tabelas.

## Resultados

- `resultados/calibracao_M.csv` — tempo médio (± desvio padrão), comparações e movimentações por M.
- `resultados/resultados_experimentos.csv` — o mesmo por perfil, tamanho e versão.
- `resultados/maquina.txt` — ambiente em que os resultados acima foram obtidos.
- `resultados/graficos/` e `resultados/tabelas/` — gerados com `make graficos` (não versionados).
