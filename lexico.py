"""
lexico.py - Especificação do analisador léxico da MiniLang (gerado pelo PLY lex).

O PLY faz aqui o papel do JFlex/Flex: eu só descrevo os tokens com
expressões regulares e a biblioteca monta o analisador por mim.
"""

import sys
import ply.lex as lex

# Palavras reservadas. O identificador é lido primeiro como ID e depois
# trocado pelo tipo certo se estiver nesta tabela.
reservadas = {
    "int": "TIPO", "float": "TIPO", "bool": "TIPO",
    "if": "IF", "else": "ELSE", "while": "WHILE",
    "true": "TRUE", "false": "FALSE",
}

tokens = [
    "ID", "NUM_INT", "NUM_FLOAT",
    "MAIS", "MENOS", "VEZES", "DIV", "MOD",
    "EQ", "NE", "LE", "GE", "LT", "GT",
    "AND", "OR", "NOT", "ATRIB",
    "ABRE_PAR", "FECHA_PAR", "ABRE_CHAVE", "FECHA_CHAVE", "PONTOVIRGULA",
] + sorted(set(reservadas.values()))

# Operadores e símbolos. O PLY testa as regras de texto da mais longa para a
# mais curta, então "==" é tentado antes de "=" e "<=" antes de "<".
t_MAIS = r"\+"
t_MENOS = r"-"
t_VEZES = r"\*"
t_DIV = r"/"
t_MOD = r"%"
t_EQ = r"=="
t_NE = r"!="
t_LE = r"<="
t_GE = r">="
t_LT = r"<"
t_GT = r">"
t_AND = r"&&"
t_OR = r"\|\|"
t_NOT = r"!"
t_ATRIB = r"="
t_ABRE_PAR = r"\("
t_FECHA_PAR = r"\)"
t_ABRE_CHAVE = r"\{"
t_FECHA_CHAVE = r"\}"
t_PONTOVIRGULA = r";"

t_ignore = " \t\r"                  # espaços não viram token
t_ignore_COMENTARIO = r"//[^\n]*"   # comentário de linha


# Os números guardam o texto original; quem converte para int/float é o parser.
def t_NUM_FLOAT(t):
    r"\d+\.\d+"
    return t


def t_NUM_INT(t):
    r"\d+"
    return t


def t_ID(t):
    r"[A-Za-z_][A-Za-z_0-9]*"
    t.type = reservadas.get(t.value, "ID")
    return t


def t_newline(t):
    r"\n+"
    t.lexer.lineno += len(t.value)  # só conto as linhas, sem gerar token


def calcular_coluna(texto, posicao):
    """Converte a posição absoluta no texto em número de coluna (começa em 1)."""
    inicio_da_linha = texto.rfind("\n", 0, posicao) + 1
    return posicao - inicio_da_linha + 1


def t_error(t):
    # Caractere que nenhuma regra reconhece: anoto o erro e pulo o caractere.
    coluna = calcular_coluna(t.lexer.lexdata, t.lexpos)
    t.lexer.erros.append(("LÉXICO", t.lexer.lineno, coluna,
                          f"caractere inválido '{t.value[0]}'"))
    t.lexer.skip(1)


def criar_lexer():
    """Cria um lexer novo (cada análise começa do zero, na linha 1)."""
    lexer = lex.lex(module=sys.modules[__name__])
    lexer.erros = []
    return lexer


def tokenizar(codigo):
    """Roda só a fase léxica. Devolve (lista de tokens, lista de erros léxicos)."""
    lexer = criar_lexer()
    lexer.input(codigo)
    lista = list(iter(lexer.token, None))
    return lista, lexer.erros
