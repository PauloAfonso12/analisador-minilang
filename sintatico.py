"""
sintatico.py - Gramática livre de contexto da MiniLang (gerada pelo PLY yacc).

Cada função p_xxx abaixo tem a regra da gramática escrita no docstring e,
no corpo, a ação que monta o nó da árvore sintática. O PLY transforma isso
num analisador LALR(1), o mesmo tipo de analisador que o JCup / Bison geram.
"""

import sys
import ply.yacc as yacc

from lexico import tokens, criar_lexer, calcular_coluna  # noqa: F401 (tokens é exigido pelo PLY)
from arvore import No


# ----------------------------------------------------------------------
# Programa e comandos
# ----------------------------------------------------------------------
def p_programa(p):
    "programa : lista_comandos"
    p[0] = No("Programa", p[1])


def p_lista_comandos(p):
    "lista_comandos : lista_comandos comando"
    p[0] = p[1]
    if p[2] is not None:      # comandos com erro viram None, então pulo eles
        p[0].append(p[2])


def p_lista_comandos_vazia(p):
    "lista_comandos :"
    p[0] = []


def p_comando(p):
    """comando : declaracao
               | atribuicao
               | condicional
               | repeticao
               | bloco"""
    p[0] = p[1]


def p_comando_erro(p):
    "comando : error PONTOVIRGULA"
    # Recuperação de erro: se o comando está quebrado, o parser descarta tudo
    # até o próximo ';' e segue em frente, assim dá para achar mais de um erro.
    p[0] = None


def p_declaracao(p):
    """declaracao : TIPO ID PONTOVIRGULA
                  | TIPO ID ATRIB expressao PONTOVIRGULA"""
    linha, coluna = _pos(p, 2)
    inicial = [p[4]] if len(p) == 6 else []
    p[0] = No("Declaracao", inicial, valor=(p[1], p[2]), linha=linha, coluna=coluna)


def p_atribuicao(p):
    "atribuicao : ID ATRIB expressao PONTOVIRGULA"
    linha, coluna = _pos(p, 1)
    p[0] = No("Atribuicao", [p[3]], valor=p[1], linha=linha, coluna=coluna)


def p_condicional(p):
    """condicional : IF ABRE_PAR expressao FECHA_PAR bloco
                   | IF ABRE_PAR expressao FECHA_PAR bloco ELSE bloco
                   | IF ABRE_PAR expressao FECHA_PAR bloco ELSE condicional"""
    # Como o corpo do if é sempre um bloco com chaves, não existe o problema
    # do "else pendente": o else sempre pertence ao if que acabou de fechar.
    linha, coluna = _pos(p, 1)
    filhos = [p[3], p[5]] + ([p[7]] if len(p) == 8 else [])
    p[0] = No("Se", filhos, linha=linha, coluna=coluna)


def p_repeticao(p):
    "repeticao : WHILE ABRE_PAR expressao FECHA_PAR bloco"
    linha, coluna = _pos(p, 1)
    p[0] = No("Enquanto", [p[3], p[5]], linha=linha, coluna=coluna)


def p_bloco(p):
    "bloco : ABRE_CHAVE lista_comandos FECHA_CHAVE"
    linha, coluna = _pos(p, 1)
    p[0] = No("Bloco", p[2], linha=linha, coluna=coluna)


# ----------------------------------------------------------------------
# Expressões
# Cada nível de precedência tem seu próprio não-terminal, do que "gruda"
# menos (||) até o que "gruda" mais (os primários). Assim a própria
# gramática já resolve a precedência e a associatividade à esquerda.
# ----------------------------------------------------------------------
def p_expressao(p):
    "expressao : e_ou"
    p[0] = p[1]


def p_e_ou(p):
    """e_ou : e_ou OR e_e
            | e_e"""
    p[0] = _binario(p)


def p_e_e(p):
    """e_e : e_e AND e_igual
           | e_igual"""
    p[0] = _binario(p)


def p_e_igual(p):
    """e_igual : e_igual EQ e_rel
               | e_igual NE e_rel
               | e_rel"""
    p[0] = _binario(p)


def p_e_rel(p):
    """e_rel : e_rel LT e_soma
             | e_rel GT e_soma
             | e_rel LE e_soma
             | e_rel GE e_soma
             | e_soma"""
    p[0] = _binario(p)


def p_e_soma(p):
    """e_soma : e_soma MAIS e_termo
              | e_soma MENOS e_termo
              | e_termo"""
    p[0] = _binario(p)


def p_e_termo(p):
    """e_termo : e_termo VEZES e_unario
               | e_termo DIV e_unario
               | e_termo MOD e_unario
               | e_unario"""
    p[0] = _binario(p)


def p_e_unario(p):
    """e_unario : NOT e_unario
                | MENOS e_unario
                | e_primario"""
    if len(p) == 2:
        p[0] = p[1]
    else:
        linha, coluna = _pos(p, 1)
        p[0] = No("UnOp", [p[2]], valor=p[1], linha=linha, coluna=coluna)


def p_primario_int(p):
    "e_primario : NUM_INT"
    linha, coluna = _pos(p, 1)
    p[0] = No("LitInt", valor=int(p[1]), linha=linha, coluna=coluna)


def p_primario_float(p):
    "e_primario : NUM_FLOAT"
    linha, coluna = _pos(p, 1)
    p[0] = No("LitFloat", valor=float(p[1]), linha=linha, coluna=coluna)


def p_primario_bool(p):
    """e_primario : TRUE
                  | FALSE"""
    linha, coluna = _pos(p, 1)
    p[0] = No("LitBool", valor=(p[1] == "true"), linha=linha, coluna=coluna)


def p_primario_var(p):
    "e_primario : ID"
    linha, coluna = _pos(p, 1)
    p[0] = No("Var", valor=p[1], linha=linha, coluna=coluna)


def p_primario_parenteses(p):
    "e_primario : ABRE_PAR expressao FECHA_PAR"
    p[0] = p[2]  # os parênteses só servem para agrupar, não viram nó


# ----------------------------------------------------------------------
# Funções de apoio
# ----------------------------------------------------------------------
def _pos(p, n):
    """Linha e coluna do símbolo n da regra (só vale para terminais)."""
    return p.lineno(n), calcular_coluna(p.lexer.lexdata, p.lexpos(n))


def _binario(p):
    """Serve para todos os níveis binários: ou devolve o filho, ou cria o nó."""
    if len(p) == 2:
        return p[1]
    linha, coluna = _pos(p, 2)  # a posição do nó é a do operador
    return No("BinOp", [p[1], p[3]], valor=p[2], linha=linha, coluna=coluna)


class _Rastreador:
    """
    Embrulha o lexer só para eu saber quais foram os últimos tokens lidos.
    Isso ajuda a explicar melhor os erros (onde o arquivo acabou, o que veio antes).
    """

    def __init__(self, lexer):
        self.lexer = lexer
        self.ultimo = None      # último token entregue ao parser
        self.anterior = None    # o token antes dele

    @property
    def lexdata(self):
        return self.lexer.lexdata

    @property
    def lineno(self):
        return self.lexer.lineno

    def input(self, dados):
        self.lexer.input(dados)

    def token(self):
        t = self.lexer.token()
        if t is not None:
            self.anterior = self.ultimo
            self.ultimo = t
        return t


# estado compartilhado entre o p_error e a função analisar_sintaxe
_estado = {"erros": [], "rastreador": None}


def p_error(p):
    """Chamada pelo PLY sempre que o token atual não encaixa na gramática."""
    rastreador = _estado["rastreador"]
    if p is None:
        # acabou o arquivo e a gramática ainda esperava algo (ex.: faltou '}')
        ultimo = rastreador.ultimo
        if ultimo is None:
            return
        coluna = calcular_coluna(rastreador.lexdata, ultimo.lexpos)
        _estado["erros"].append(("SINTÁTICO", ultimo.lineno, coluna,
                                 "fim de arquivo inesperado: faltou fechar algum bloco ou terminar um comando"))
        return

    coluna = calcular_coluna(rastreador.lexdata, p.lexpos)
    mensagem = f"token inesperado '{p.value}'"
    # Erro clássico: o esquecimento está no fim da linha anterior (um ';' ou ')').
    anterior = rastreador.anterior
    if anterior is not None and anterior.lineno < p.lineno:
        mensagem += f"; confira se faltou algo no fim da linha {anterior.lineno}"
    _estado["erros"].append(("SINTÁTICO", p.lineno, coluna, mensagem))


# write_tables=False evita criar arquivos parsetab.py / parser.out no disco
_analisador = yacc.yacc(module=sys.modules[__name__], write_tables=False,
                        debug=False, errorlog=yacc.NullLogger())


def analisar_sintaxe(codigo):
    """Roda o parser. Devolve (árvore, lista de erros sintáticos)."""
    rastreador = _Rastreador(criar_lexer())
    _estado["erros"] = []
    _estado["rastreador"] = rastreador
    arvore = _analisador.parse(codigo, lexer=rastreador)
    return arvore, _estado["erros"]
