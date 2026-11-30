#!/usr/bin/env bash
# Coleta informações do ambiente de execução (seção Metodologia do artigo).
# Uso: ./scripts/info_maquina.sh > resultados/maquina.txt   (ou: make maquina)

echo "Data da coleta: $(date '+%Y-%m-%d %H:%M:%S %z')"
echo

echo "== Sistema operacional =="
grep -E '^PRETTY_NAME=' /etc/os-release 2>/dev/null | cut -d= -f2 | tr -d '"'
echo "Kernel: $(uname -srm)"
echo

echo "== Processador =="
LC_ALL=C lscpu | grep -E '^(Architecture|Model name|CPU\(s\)|Thread\(s\) per core|Core\(s\) per socket|Socket\(s\)|CPU max MHz|CPU min MHz|L1d cache|L1i cache|L2 cache|L3 cache):'
gov=$(cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor 2>/dev/null | sort -u | tr '\n' ' ')
[ -n "$gov" ] && echo "Governor de frequencia: $gov"
echo

echo "== Memoria =="
awk '/MemTotal/ {printf "RAM total: %.1f GiB\n", $2/1048576}' /proc/meminfo
echo

echo "== Compilador =="
gcc --version | head -n1
echo "Flags: $(grep -E '^CFLAGS' Makefile | cut -d= -f2- | xargs)"
echo

echo "== Outros =="
echo "Limite de pilha (ulimit -s): $(ulimit -s) KiB"
echo "Carga no momento da coleta: $(cut -d' ' -f1-3 /proc/loadavg)"
