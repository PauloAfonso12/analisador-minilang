"""
testes.py - Roda todos os exemplos da pasta exemplos/ e confere o resultado.

Para cada arquivo eu escrevo o que espero: quantos erros e de que fase.
Uso: python testes.py
"""

import os
import sys

from main import analisar

# (arquivo, categorias de erro esperadas na ordem do código, trecho esperado da 1ª mensagem)
CASOS = [
    ("valido_01_basico.mini",                  [], ""),
    ("valido_02_controle.mini",                [], ""),
    ("valido_03_escopo.mini",                  [], ""),
    ("invalido_lexico.mini",                   ["LÉXICO"] * 2, "caractere inválido"),
    ("invalido_sintatico_01_ponto_virgula.mini", ["SINTÁTICO"], "token inesperado 'int'"),
    ("invalido_sintatico_02_parenteses.mini",  ["SINTÁTICO"], "token inesperado '{'"),
    ("invalido_sintatico_03_chave.mini",       ["SINTÁTICO"], "fim de arquivo inesperado"),
    ("invalido_semantico_01_declaracao.mini",  ["SEMÂNTICO"] * 3, "não foi declarada"),
    ("invalido_semantico_02_tipos.mini",       ["SEMÂNTICO"] * 6, "não é possível inicializar"),
    ("invalido_semantico_03_escopo.mini",      ["SEMÂNTICO"], "'temp' não foi declarada"),
]


def executar():
    """Devolve uma lista de dicionários com o resultado de cada caso."""
    pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exemplos")
    resultados = []
    for nome, categorias, trecho in CASOS:
        with open(os.path.join(pasta, nome), encoding="utf-8") as f:
            codigo = f.read()
        _, _, erros = analisar(codigo)
        erros = sorted(erros, key=lambda e: (e[1], e[2]))
        obtidas = [e[0] for e in erros]
        ok = obtidas == categorias and (not trecho or trecho in erros[0][3])
        resultados.append({"arquivo": nome, "esperado": categorias, "obtido": obtidas,
                           "ok": ok, "erros": erros})
    return resultados


def main():
    resultados = executar()
    for r in resultados:
        situacao = "OK    " if r["ok"] else "FALHOU"
        print(f"[{situacao}] {r['arquivo']:<44} erros esperados={len(r['esperado'])} obtidos={len(r['obtido'])}")
    aprovados = sum(r["ok"] for r in resultados)
    print(f"\n{aprovados}/{len(resultados)} testes passaram.")
    sys.exit(0 if aprovados == len(resultados) else 1)


if __name__ == "__main__":
    main()
