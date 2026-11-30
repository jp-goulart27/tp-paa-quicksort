CC = gcc
CFLAGS = -Wall -Wextra -O2 -std=c11
LDLIBS = -lm
TARGET = quicksort_exp
SRCS = src/main.c src/quicksort.c src/gerador.c
PYTHON ?= python3

all: $(TARGET)

$(TARGET): $(SRCS) src/quicksort.h src/gerador.h
	$(CC) $(CFLAGS) -o $(TARGET) $(SRCS) $(LDLIBS)

run: $(TARGET)
	./$(TARGET)

maquina:
	./scripts/info_maquina.sh > resultados/maquina.txt

graficos:
	$(PYTHON) scripts/gerar_graficos.py

clean:
	rm -f $(TARGET) *.o

.PHONY: all run maquina graficos clean
