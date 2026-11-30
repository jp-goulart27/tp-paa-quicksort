#!/usr/bin/env python3
"""Gera gráficos (PDF/PNG) e tabelas LaTeX a partir dos CSVs em resultados/.

Uso: python3 scripts/gerar_graficos.py   (ou: make graficos)
Dependência: matplotlib (ver requirements.txt).
"""
import csv
import os
from collections import defaultdict

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib-cache")
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR_RES = os.path.join(RAIZ, "resultados")
DIR_GRAF = os.path.join(DIR_RES, "graficos")
DIR_TAB = os.path.join(DIR_RES, "tabelas")

VERSOES = ["Tradicional", "Hibrido", "Hibrido_Mediana3"]
ROTULO_VERSAO = {
    "Tradicional": "Tradicional",
    "Hibrido": "Híbrido",
    "Hibrido_Mediana3": "Híbrido + Mediana de 3",
}
ESTILO = {
    "Tradicional": dict(marker="o", linestyle="-"),
    "Hibrido": dict(marker="s", linestyle="--"),
    "Hibrido_Mediana3": dict(marker="^", linestyle="-."),
}
PERFIS = ["Aleatorio", "Ordenado", "Inverso", "Repetidos", "Pior_Caso_Tradicional"]
ROTULO_PERFIL = {
    "Aleatorio": "Aleatório",
    "Ordenado": "Ordenado",
    "Inverso": "Inverso",
    "Repetidos": "Muitos repetidos",
    "Pior_Caso_Tradicional": "Pior caso (tradicional)",
}
METRICAS = {
    "tempo_medio_ms": "Tempo médio (ms)",
    "comparacoes_medias": "Comparações",
    "movimentacoes_medias": "Movimentações",
}


def escala_y(ax, metrica):
    """Log para tempo/comparações; symlog para movimentações (há valores 0,
    ex.: versão tradicional em vetor ordenado não faz nenhuma troca)."""
    if metrica == "movimentacoes_medias":
        ax.set_yscale("symlog", linthresh=1)
        ax.set_ylim(bottom=0, top=ax.get_ylim()[1] * 3)
    else:
        ax.set_yscale("log")


def ler_csv(nome):
    with open(os.path.join(DIR_RES, nome), newline="") as f:
        return list(csv.DictReader(f))


def salvar(fig, nome):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(DIR_GRAF, f"{nome}.{ext}"), bbox_inches="tight", dpi=150)
    plt.close(fig)


def grafico_calibracao(calib):
    ms = [int(r["M"]) for r in calib]
    tempos = [float(r["tempo_medio_ms"]) for r in calib]
    dps = [float(r.get("tempo_desvio_ms", 0) or 0) for r in calib]
    comps = [int(r["comparacoes"]) for r in calib]
    movs = [int(r["movimentacoes"]) for r in calib]

    fig, ax1 = plt.subplots(figsize=(6, 3.8))
    ax1.errorbar(ms, tempos, yerr=dps, marker="o", capsize=4, color="tab:blue", label="Tempo médio")
    ax1.set_xlabel("M (tamanho limite para Insertion Sort)")
    ax1.set_ylabel("Tempo médio (ms)", color="tab:blue")
    ax1.set_xticks(ms)
    ax1.grid(alpha=0.3)
    ax2 = ax1.twinx()
    ax2.plot(ms, comps, marker="s", linestyle="--", color="tab:orange", label="Comparações")
    ax2.plot(ms, movs, marker="^", linestyle=":", color="tab:green", label="Movimentações")
    ax2.set_ylabel("Operações (média)")
    linhas = ax1.get_legend_handles_labels()
    linhas2 = ax2.get_legend_handles_labels()
    ax1.legend(linhas[0] + linhas2[0], linhas[1] + linhas2[1], loc="upper center",
               bbox_to_anchor=(0.5, -0.18), ncol=3, fontsize=8)
    ax1.set_title("Calibração de M (Quicksort híbrido, vetores aleatórios)")
    salvar(fig, "calibracao_M")


def indexar(exp):
    d = defaultdict(dict)  # (perfil, versao) -> {n: linha}
    for r in exp:
        d[(r["perfil"], r["versao"])][int(r["tamanho"])] = r
    return d


def grafico_por_perfil(idx, tamanhos, metrica):
    fig, axes = plt.subplots(1, len(PERFIS), figsize=(18, 3.8))
    for ax, perfil in zip(axes, PERFIS):
        for v in VERSOES:
            ys = [float(idx[(perfil, v)][n][metrica]) for n in tamanhos]
            ax.plot(tamanhos, ys, label=ROTULO_VERSAO[v], **ESTILO[v])
        ax.set_title(ROTULO_PERFIL[perfil])
        ax.set_xlabel("N")
        ax.set_xscale("log")
        escala_y(ax, metrica)
        ax.set_xticks(tamanhos)
        ax.set_xticklabels([f"{n // 1000}k" for n in tamanhos])
        ax.grid(alpha=0.3, which="both")
    axes[0].set_ylabel(METRICAS[metrica] + " — escala log")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.08))
    salvar(fig, f"{metrica}_por_perfil")


def grafico_barras_maior_n(idx, n_max):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    largura = 0.27
    xs = range(len(PERFIS))
    for ax, metrica in zip(axes, METRICAS):
        for i, v in enumerate(VERSOES):
            ys = [float(idx[(p, v)][n_max][metrica]) for p in PERFIS]
            ax.bar([x + (i - 1) * largura for x in xs], ys, largura, label=ROTULO_VERSAO[v])
        ax.set_xticks(list(xs))
        ax.set_xticklabels([ROTULO_PERFIL[p] for p in PERFIS], rotation=25, ha="right", fontsize=8)
        escala_y(ax, metrica)
        ax.set_title(f"{METRICAS[metrica]} (N = {n_max})")
        ax.grid(alpha=0.3, axis="y")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.08))
    salvar(fig, f"comparacao_N{n_max}")


def grafico_pior_caso(idx, tamanhos):
    """Tempo da versão tradicional no pior caso vs. curva c·n² ajustada."""
    perfil = "Pior_Caso_Tradicional"
    fig, ax = plt.subplots(figsize=(6, 3.8))
    for v in VERSOES:
        ys = [float(idx[(perfil, v)][n]["tempo_medio_ms"]) for n in tamanhos]
        ax.plot(tamanhos, ys, label=ROTULO_VERSAO[v], **ESTILO[v])
    t_ref = float(idx[(perfil, "Tradicional")][tamanhos[-1]]["tempo_medio_ms"])
    c = t_ref / tamanhos[-1] ** 2
    ax.plot(tamanhos, [c * n * n for n in tamanhos], color="gray", alpha=0.6, label="c·n² (referência)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("N")
    ax.set_ylabel("Tempo médio (ms) — escala log")
    ax.set_title("Pior caso da versão tradicional (vetor ordenado)")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8)
    salvar(fig, "pior_caso")


def fmt_int(x):
    return f"{int(x):,}".replace(",", ".")


def tabela_latex(idx, tamanhos):
    """Uma tabela por perfil: N x versão, com tempo (± dp), comparações e movimentações."""
    linhas = []
    for perfil in PERFIS:
        linhas += [
            r"\begin{table}[htb]",
            r"\centering\small",
            rf"\caption{{Resultados -- perfil {ROTULO_PERFIL[perfil]}}}",
            rf"\label{{tab:{perfil.lower()}}}",
            r"\begin{tabular}{rlrrr}",
            r"\hline",
            r"N & Versão & Tempo (ms) & Comparações & Movimentações \\",
            r"\hline",
        ]
        for n in tamanhos:
            for i, v in enumerate(VERSOES):
                r = idx[(perfil, v)][n]
                t = float(r["tempo_medio_ms"])
                dp = float(r.get("tempo_desvio_ms", 0) or 0)
                n_txt = fmt_int(n) if i == 0 else ""
                linhas.append(
                    f"{n_txt} & {ROTULO_VERSAO[v]} & {t:.4f} $\\pm$ {dp:.4f} & "
                    f"{fmt_int(r['comparacoes_medias'])} & {fmt_int(r['movimentacoes_medias'])} \\\\"
                )
            linhas.append(r"\hline")
        linhas += [r"\end{tabular}", r"\end{table}", ""]
    with open(os.path.join(DIR_TAB, "tabelas_resultados.tex"), "w") as f:
        f.write("\n".join(linhas))


def tabela_calibracao_latex(calib):
    linhas = [
        r"\begin{table}[htb]",
        r"\centering\small",
        r"\caption{Calibração de M (vetores aleatórios, N = 20.000)}",
        r"\label{tab:calibracao}",
        r"\begin{tabular}{rrrr}",
        r"\hline",
        r"M & Tempo (ms) & Comparações & Movimentações \\",
        r"\hline",
    ]
    for r in calib:
        dp = float(r.get("tempo_desvio_ms", 0) or 0)
        linhas.append(
            f"{r['M']} & {float(r['tempo_medio_ms']):.4f} $\\pm$ {dp:.4f} & "
            f"{fmt_int(r['comparacoes'])} & {fmt_int(r['movimentacoes'])} \\\\"
        )
    linhas += [r"\hline", r"\end{tabular}", r"\end{table}", ""]
    with open(os.path.join(DIR_TAB, "tabela_calibracao.tex"), "w") as f:
        f.write("\n".join(linhas))


def main():
    os.makedirs(DIR_GRAF, exist_ok=True)
    os.makedirs(DIR_TAB, exist_ok=True)

    calib = ler_csv("calibracao_M.csv")
    exp = ler_csv("resultados_experimentos.csv")
    idx = indexar(exp)
    tamanhos = sorted({int(r["tamanho"]) for r in exp})

    grafico_calibracao(calib)
    for metrica in METRICAS:
        grafico_por_perfil(idx, tamanhos, metrica)
    grafico_barras_maior_n(idx, tamanhos[-1])
    grafico_pior_caso(idx, tamanhos)
    tabela_latex(idx, tamanhos)
    tabela_calibracao_latex(calib)
    print(f"Gráficos em {os.path.relpath(DIR_GRAF, RAIZ)}/ e tabelas em {os.path.relpath(DIR_TAB, RAIZ)}/")


if __name__ == "__main__":
    main()
