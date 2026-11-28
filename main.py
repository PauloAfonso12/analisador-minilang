"""
main.py - Analisador léxico, sintático e semântico da MiniLang.

Uso:
    python main.py exemplos/valido_01_basico.mini

As fases rodam em sequência e cada uma só começa se a anterior terminou sem erros:
    léxica  ->  sintática  ->  semântica
"""

import sys

from lexico import tokenizar
from sintatico import analisar_sintaxe
from semantico import AnalisadorSemantico
from arvore import desenhar_arvore


def analisar(codigo):
    """Roda as três fases. Devolve (árvore, tabela de símbolos, lista de erros)."""
    _, erros = tokenizar(codigo)
    if erros:
        return None, None, erros          # erro léxico: nem tento o parser

    arvore, erros = analisar_sintaxe(codigo)
    if erros:
        return None, None, erros          # erro sintático: a árvore não é confiável

    semantico = AnalisadorSemantico()
    erros = semantico.analisar(arvore)
    return arvore, semantico.tabela, erros


def _formatar_tabela(tabela):
    cabecalho = ("Nome", "Tipo", "Escopo", "Nível", "Declarada em")
    linhas = [(s.nome, s.tipo, s.escopo, str(s.nivel), f"{s.linha}:{s.coluna}")
              for s in tabela.todos]
    larguras = [max(len(str(l[i])) for l in [cabecalho] + linhas) for i in range(5)]

    def montar(l):
        return "| " + " | ".join(str(c).ljust(larguras[i]) for i, c in enumerate(l)) + " |"

    separador = "+-" + "-+-".join("-" * w for w in larguras) + "-+"
    saida = [separador, montar(cabecalho), separador] + [montar(l) for l in linhas] + [separador]
    return "\n".join(saida)


def exibir(codigo, arvore, tabela, erros):
    print("CÓDIGO-FONTE")
    for numero, linha in enumerate(codigo.splitlines(), start=1):
        print(f"{numero:>3} | {linha}")

    print("\nESTRUTURA SINTÁTICA")
    if arvore is None:
        print("(não gerada: o código tem erros léxicos ou sintáticos)")
    else:
        print(desenhar_arvore(arvore))

    print("\nTABELA DE SÍMBOLOS")
    if tabela is None:
        print("(não gerada: o código tem erros léxicos ou sintáticos)")
    elif not tabela.todos:
        print("(nenhuma variável declarada)")
    else:
        print(_formatar_tabela(tabela))

    print("\nERROS")
    if not erros:
        print("Nenhum erro encontrado.")
    for categoria, linha, coluna, mensagem in sorted(erros, key=lambda e: (e[1], e[2])):
        print(f"[{categoria}] linha {linha}, coluna {coluna}: {mensagem}")

    print("\nResultado:", "programa VÁLIDO" if not erros else f"programa INVÁLIDO ({len(erros)} erro(s))")


def main():
    if len(sys.argv) != 2:
        print("Uso: python main.py <arquivo.mini>")
        sys.exit(2)
    with open(sys.argv[1], encoding="utf-8") as f:
        codigo = f.read()
    arvore, tabela, erros = analisar(codigo)
    exibir(codigo, arvore, tabela, erros)
    sys.exit(1 if erros else 0)


if __name__ == "__main__":
    main()
