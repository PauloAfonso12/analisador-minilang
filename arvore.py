"""
arvore.py - Nós da árvore sintática (AST) e a função que desenha a árvore.

O parser monta essa árvore enquanto reconhece o programa, e a análise
semântica depois caminha por ela preenchendo o tipo de cada expressão.
"""


class No:
    def __init__(self, tipo, filhos=None, valor=None, linha=0, coluna=0):
        self.tipo = tipo            # "Programa", "Bloco", "BinOp", "Var", ...
        self.filhos = filhos or []  # sub-árvores
        self.valor = valor          # operador, nome da variável, literal, etc.
        self.linha = linha          # onde o nó começa no código-fonte
        self.coluna = coluna
        self.tipo_dado = None       # int / float / bool, preenchido pelo semântico


# Alguns nós ficam mais legíveis se cada filho tiver um "papel" escrito antes dele.
PAPEIS = {
    "Declaracao": ["valor inicial"],
    "Atribuicao": ["valor"],
    "Se": ["condição", "então", "senão"],
    "Enquanto": ["condição", "corpo"],
    "BinOp": ["esq", "dir"],
    "UnOp": ["operando"],
}


def _rotulo(no):
    """Texto que aparece na árvore para cada tipo de nó."""
    if no.tipo == "Declaracao":
        tipo, nome = no.valor
        texto = f"Declaração {tipo} {nome}"
    elif no.tipo == "Atribuicao":
        texto = f"Atribuição {no.valor}"
    elif no.tipo == "BinOp":
        texto = f"Operação binária '{no.valor}'"
    elif no.tipo == "UnOp":
        texto = f"Operação unária '{no.valor}'"
    elif no.tipo == "LitInt":
        texto = f"Inteiro {no.valor}"
    elif no.tipo == "LitFloat":
        texto = f"Real {no.valor}"
    elif no.tipo == "LitBool":
        texto = f"Booleano {str(no.valor).lower()}"
    elif no.tipo == "Var":
        texto = f"Variável {no.valor}"
    else:
        texto = no.tipo  # Programa, Bloco, Se, Enquanto
    # depois da análise semântica, as expressões mostram o tipo que o analisador descobriu
    if no.tipo_dado is not None:
        texto += f" : {no.tipo_dado}"
    return texto


def desenhar_arvore(raiz):
    """Devolve a árvore como texto, usando os caracteres ├── └── │."""
    linhas = [_rotulo(raiz)]

    def descer(no, prefixo):
        papeis = PAPEIS.get(no.tipo, [])
        for i, filho in enumerate(no.filhos):
            eh_ultimo = i == len(no.filhos) - 1
            ramo = "└── " if eh_ultimo else "├── "
            papel = f"{papeis[i]}: " if i < len(papeis) else ""
            linhas.append(prefixo + ramo + papel + _rotulo(filho))
            descer(filho, prefixo + ("    " if eh_ultimo else "│   "))

    descer(raiz, "")
    return "\n".join(linhas)
