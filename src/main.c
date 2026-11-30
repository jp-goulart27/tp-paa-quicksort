#define _POSIX_C_SOURCE 199309L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include "quicksort.h"
#include "gerador.h"

// Número de repetições por combinação (algoritmo, perfil, tamanho).
// O enunciado exige no mínimo 5; usamos 30 por padrão para reduzir a
// instabilidade das medições muito curtas. Pode ser alterado via linha
// de comando: ./quicksort_exp [repeticoes]
#define REPETICOES_PADRAO 30
#define REPETICOES_MINIMO 5

#define ARQ_FALHAS "resultados/falhas.log"

static int REPETICOES = REPETICOES_PADRAO;
static int total_falhas = 0;
static FILE *log_falhas = NULL;

// Registra uma falha de ordenação (sem abortar) em stderr e em resultados/falhas.log
static void registrar_falha(const char *contexto, int n, const char *versao, int rep) {
    total_falhas++;
    fprintf(stderr, "FALHA: vetor nao ordenado (%s, N=%d, Versao=%s, Rep=%d)\n",
            contexto, n, versao, rep);
    if (!log_falhas) log_falhas = fopen(ARQ_FALHAS, "w");
    if (log_falhas) {
        fprintf(log_falhas, "%s,N=%d,%s,rep=%d\n", contexto, n, versao, rep);
        fflush(log_falhas);
    }
}

static double obter_tempo_ms(struct timespec inicio, struct timespec fim) {
    return (fim.tv_sec - inicio.tv_sec) * 1000.0 +
           (fim.tv_nsec - inicio.tv_nsec) / 1e6;
}

// Desvio padrão amostral a partir da soma e da soma dos quadrados
static double desvio_padrao(double soma, double soma_q, int n) {
    if (n < 2) return 0.0;
    double media = soma / n;
    double var = (soma_q - n * media * media) / (n - 1);
    return var > 0.0 ? sqrt(var) : 0.0;
}

static FILE *abrir_csv(const char *caminho) {
    FILE *f = fopen(caminho, "w");
    if (!f) {
        fprintf(stderr, "Erro ao abrir '%s' (a pasta 'resultados/' existe?)\n", caminho);
        exit(1);
    }
    return f;
}

// Etapa 1: Calibração de M em entradas próprias (separadas da comparação final)
int calibrar_M(void) {
    int candidatos_M[] = {5, 10, 20, 30, 50};
    int qtd_M = 5;
    int n_calibracao = 20000;

    int *orig = malloc(n_calibracao * sizeof(int));
    int *copia = malloc(n_calibracao * sizeof(int));

    FILE *csv = abrir_csv("resultados/calibracao_M.csv");
    fprintf(csv, "M,repeticoes,tempo_medio_ms,tempo_desvio_ms,comparacoes,movimentacoes\n");

    int melhor_M = candidatos_M[0];
    double menor_tempo = 1e18;

    printf("=== ETAPA 1: CALIBRACAO DE M (N = %d, %d repeticoes) ===\n",
           n_calibracao, REPETICOES);

    for (int i = 0; i < qtd_M; i++) {
        int M = candidatos_M[i];
        double soma_tempo = 0.0, soma_q = 0.0;
        uint64_t soma_comp = 0, soma_mov = 0;

        for (int r = 0; r < REPETICOES; r++) {
            // Seed diferente da usada nos testes finais (mesmas entradas para todo M)
            gerar_vetor(orig, n_calibracao, PERFIL_ALEATORIO, 9000 + r);
            memcpy(copia, orig, n_calibracao * sizeof(int));

            Metricas m = {0, 0};
            struct timespec t0, t1;

            clock_gettime(CLOCK_MONOTONIC, &t0);
            quicksort_hibrido(copia, 0, n_calibracao - 1, M, &m);
            clock_gettime(CLOCK_MONOTONIC, &t1);

            if (!esta_ordenado(copia, n_calibracao)) {
                char ctx[32];
                snprintf(ctx, sizeof ctx, "Calibracao_M=%d", M);
                registrar_falha(ctx, n_calibracao, "Hibrido", r);
            }

            double t = obter_tempo_ms(t0, t1);
            soma_tempo += t;
            soma_q += t * t;
            soma_comp += m.comparacoes;
            soma_mov += m.movimentacoes;
        }

        double media_tempo = soma_tempo / REPETICOES;
        double dp = desvio_padrao(soma_tempo, soma_q, REPETICOES);
        printf("M = %2d | Tempo medio: %8.4f ms (dp %.4f) | Comp: %lu | Mov: %lu\n",
               M, media_tempo, dp, soma_comp / REPETICOES, soma_mov / REPETICOES);
        fprintf(csv, "%d,%d,%.6f,%.6f,%lu,%lu\n",
                M, REPETICOES, media_tempo, dp,
                soma_comp / REPETICOES, soma_mov / REPETICOES);

        if (media_tempo < menor_tempo) {
            menor_tempo = media_tempo;
            melhor_M = M;
        }
    }

    fclose(csv);
    free(orig);
    free(copia);
    printf("-> Melhor M selecionado: %d\n\n", melhor_M);
    return melhor_M;
}

// Etapa 2: Experimento principal comparando as 3 versões
void executar_experimentos(int M_escolhido) {
    int tamanhos[] = {1000, 5000, 10000, 50000};
    int qtd_tamanhos = 4;
    PerfilEntrada perfis[] = {
        PERFIL_ALEATORIO,
        PERFIL_ORDENADO,
        PERFIL_INVERSO,
        PERFIL_REPETIDOS,
        PERFIL_PIOR_CASO
    };
    int qtd_perfis = 5;
    const char *nomes_versoes[3] = {"Tradicional", "Hibrido", "Hibrido_Mediana3"};

    FILE *csv = abrir_csv("resultados/resultados_experimentos.csv");
    fprintf(csv, "perfil,tamanho,versao,M,repeticoes,tempo_medio_ms,tempo_desvio_ms,"
                 "comparacoes_medias,movimentacoes_medias\n");

    printf("=== ETAPA 2: EXPERIMENTOS COMPARATIVOS (M = %d, %d repeticoes) ===\n",
           M_escolhido, REPETICOES);

    for (int p = 0; p < qtd_perfis; p++) {
        for (int t = 0; t < qtd_tamanhos; t++) {
            int n = tamanhos[t];
            int *orig = malloc(n * sizeof(int));
            int *copia = malloc(n * sizeof(int));

            double tempo_acc[3] = {0.0, 0.0, 0.0};
            double tempo_q[3] = {0.0, 0.0, 0.0};
            uint64_t comp_acc[3] = {0, 0, 0};
            uint64_t mov_acc[3] = {0, 0, 0};

            for (int r = 0; r < REPETICOES; r++) {
                gerar_vetor(orig, n, perfis[p], 100 + r);

                for (int v = 0; v < 3; v++) {
                    // Cada versão recebe uma cópia idêntica do mesmo vetor original
                    memcpy(copia, orig, n * sizeof(int));
                    Metricas m = {0, 0};
                    struct timespec t0, t1;

                    clock_gettime(CLOCK_MONOTONIC, &t0);
                    if (v == 0) quicksort_tradicional(copia, 0, n - 1, &m);
                    else if (v == 1) quicksort_hibrido(copia, 0, n - 1, M_escolhido, &m);
                    else quicksort_mediana3(copia, 0, n - 1, M_escolhido, &m);
                    clock_gettime(CLOCK_MONOTONIC, &t1);

                    if (!esta_ordenado(copia, n)) {
                        registrar_falha(nome_perfil(perfis[p]), n, nomes_versoes[v], r);
                    }

                    double tm = obter_tempo_ms(t0, t1);
                    tempo_acc[v] += tm;
                    tempo_q[v] += tm * tm;
                    comp_acc[v] += m.comparacoes;
                    mov_acc[v] += m.movimentacoes;
                }
            }

            for (int v = 0; v < 3; v++) {
                double t_med = tempo_acc[v] / REPETICOES;
                double t_dp = desvio_padrao(tempo_acc[v], tempo_q[v], REPETICOES);
                uint64_t c_med = comp_acc[v] / REPETICOES;
                uint64_t m_med = mov_acc[v] / REPETICOES;

                printf("%-21s | N=%6d | %-16s | %10.4f ms (dp %.4f)\n",
                       nome_perfil(perfis[p]), n, nomes_versoes[v], t_med, t_dp);
                fprintf(csv, "%s,%d,%s,%d,%d,%.6f,%.6f,%lu,%lu\n",
                        nome_perfil(perfis[p]), n, nomes_versoes[v], M_escolhido,
                        REPETICOES, t_med, t_dp, c_med, m_med);
            }

            free(orig);
            free(copia);
        }
    }

    fclose(csv);
}

int main(int argc, char *argv[]) {
    if (argc > 1) {
        int rep = atoi(argv[1]);
        if (rep < REPETICOES_MINIMO) {
            fprintf(stderr, "Uso: %s [repeticoes >= %d] (padrao: %d)\n",
                    argv[0], REPETICOES_MINIMO, REPETICOES_PADRAO);
            return 1;
        }
        REPETICOES = rep;
    }

    remove(ARQ_FALHAS); // descarta log de falhas de execuções anteriores

    int melhor_M = calibrar_M();
    executar_experimentos(melhor_M);

    if (log_falhas) fclose(log_falhas);
    if (total_falhas > 0) {
        printf("\nATENCAO: %d falha(s) de ordenacao registradas em '%s'.\n",
               total_falhas, ARQ_FALHAS);
    } else {
        printf("\nTodas as execucoes produziram vetores ordenados (0 falhas).\n");
    }
    printf("Concluido! Arquivos salvos em 'resultados/'.\n");
    return total_falhas > 0 ? 2 : 0;
}
