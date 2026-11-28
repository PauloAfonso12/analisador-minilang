"""
semantico.py - Tabela de símbolos e análise semântica da MiniLang.

A análise caminha pela árvore sintática (padrão "visitor") e faz três coisas:
  1. controla escopos (global e um por bloco);
  2. descobre o tipo de cada expressão e confere se as operações fazem sentido;
  3. avisa quando uma variável é usada sem declaração ou declarada duas vezes.
"""

from dataclasses import dataclass

NUMERICOS = ("int", "float")


@dataclass
class Simbolo:
    nome: str
    tipo: str
    escopo: str    # "global", "bloco 1", "bloco 2"...
    nivel: int     # 0 = global, 1 = dentro de um bloco, 2 = bloco dentro de bloco...
    linha: int
    coluna: int


class TabelaSimbolos:
    def __init__(self):
        self.pilha = [{}]            # um dicionário por escopo aberto; o último é o atual
        self.nomes = ["global"]      # nome de cada escopo aberto
        self.todos = []              # tudo que já foi declarado (para mostrar no fim)
        self._blocos = 0

    def entrar_escopo(self):
        self._blocos += 1
        self.pilha.append({})
        self.nomes.append(f"bloco {self._blocos}")

    def sair_escopo(self):
        # os símbolos continuam na lista "todos", só somem da busca
        self.pilha.pop()
        self.nomes.pop()

    def buscar_no_escopo_atual(self, nome):
        return self.pilha[-1].get(nome)

    def buscar(self, nome):
        """Procura do escopo mais interno para o mais externo."""
        for escopo in reversed(self.pilha):
            if nome in escopo:
                return escopo[nome]
        return None

    def declarar(self, nome, tipo, linha, coluna):
        simbolo = Simbolo(nome, tipo, self.nomes[-1], len(self.pilha) - 1, linha, coluna)
        self.pilha[-1][nome] = simbolo
        self.todos.append(simbolo)
        return simbolo


def _compativel(destino, origem):
    """Pode guardar um valor do tipo 'origem' numa variável do tipo 'destino'?"""
    if origem == "erro":      # erro já foi avisado antes, não repito
        return True
    return destino == origem or (destino == "float" and origem == "int")


class AnalisadorSemantico:
    def __init__(self):
        self.tabela = TabelaSimbolos()
        self.erros = []

    def analisar(self, raiz):
        self._visitar(raiz)
        return self.erros

    def _erro(self, no, mensagem):
        self.erros.append(("SEMÂNTICO", no.linha, no.coluna, mensagem))

    def _visitar(self, no):
        resultado = getattr(self, "_visita_" + no.tipo)(no)
        no.tipo_dado = resultado   # só expressões devolvem tipo; comandos devolvem None
        return resultado

    # ---------- comandos ----------
    def _visita_Programa(self, no):
        for filho in no.filhos:
            self._visitar(filho)

    def _visita_Bloco(self, no):
        self.tabela.entrar_escopo()
        for filho in no.filhos:
            self._visitar(filho)
        self.tabela.sair_escopo()

    def _visita_Declaracao(self, no):
        tipo, nome = no.valor
        # Avalio o valor inicial ANTES de declarar a variável, então
        # "int x = x + 1;" acusa que x ainda não existe.
        tipo_inicial = self._visitar(no.filhos[0]) if no.filhos else None

        anterior = self.tabela.buscar_no_escopo_atual(nome)
        if anterior is not None:
            self._erro(no, f"variável '{nome}' já foi declarada neste escopo "
                           f"(linha {anterior.linha}, coluna {anterior.coluna})")
        else:
            self.tabela.declarar(nome, tipo, no.linha, no.coluna)

        if tipo_inicial is not None and not _compativel(tipo, tipo_inicial):
            self._erro(no.filhos[0], f"não é possível inicializar '{nome}' (tipo {tipo}) "
                                     f"com um valor do tipo {tipo_inicial}")

    def _visita_Atribuicao(self, no):
        tipo_valor = self._visitar(no.filhos[0])
        simbolo = self.tabela.buscar(no.valor)
        if simbolo is None:
            self._erro(no, f"variável '{no.valor}' não foi declarada")
        elif not _compativel(simbolo.tipo, tipo_valor):
            self._erro(no.filhos[0], f"não é possível atribuir um valor do tipo {tipo_valor} "
                                     f"à variável '{no.valor}' (tipo {simbolo.tipo})")

    def _checar_condicao(self, condicao, comando):
        tipo = self._visitar(condicao)
        if tipo not in ("bool", "erro"):
            self._erro(condicao, f"a condição do '{comando}' precisa ser bool, mas a expressão é {tipo}")

    def _visita_Se(self, no):
        self._checar_condicao(no.filhos[0], "if")
        self._visitar(no.filhos[1])          # bloco do "então"
        if len(no.filhos) == 3:
            self._visitar(no.filhos[2])      # bloco do else ou outro if encadeado

    def _visita_Enquanto(self, no):
        self._checar_condicao(no.filhos[0], "while")
        self._visitar(no.filhos[1])

    # ---------- expressões (cada uma devolve o seu tipo) ----------
    def _visita_LitInt(self, no):
        return "int"

    def _visita_LitFloat(self, no):
        return "float"

    def _visita_LitBool(self, no):
        return "bool"

    def _visita_Var(self, no):
        simbolo = self.tabela.buscar(no.valor)
        if simbolo is None:
            self._erro(no, f"variável '{no.valor}' não foi declarada")
            return "erro"
        return simbolo.tipo

    def _visita_UnOp(self, no):
        tipo = self._visitar(no.filhos[0])
        if tipo == "erro":
            return "erro"
        if no.valor == "-" and tipo in NUMERICOS:
            return tipo
        if no.valor == "!" and tipo == "bool":
            return "bool"
        esperado = "numérico (int ou float)" if no.valor == "-" else "bool"
        self._erro(no, f"o operador '{no.valor}' exige operando {esperado}, mas recebeu {tipo}")
        return "erro"

    def _visita_BinOp(self, no):
        esq = self._visitar(no.filhos[0])
        dir_ = self._visitar(no.filhos[1])
        if "erro" in (esq, dir_):
            return "erro"
        op = no.valor
        ambos_numericos = esq in NUMERICOS and dir_ in NUMERICOS

        if op in ("+", "-", "*", "/"):
            if ambos_numericos:
                return "float" if "float" in (esq, dir_) else "int"
            esperado = "numéricos (int ou float)"
        elif op == "%":
            if esq == "int" and dir_ == "int":
                return "int"
            esperado = "int"
        elif op in ("<", ">", "<=", ">="):
            if ambos_numericos:
                return "bool"
            esperado = "numéricos (int ou float)"
        elif op in ("==", "!="):
            if ambos_numericos or esq == dir_ == "bool":
                return "bool"
            esperado = "ambos numéricos ou ambos bool"
        else:  # && e ||
            if esq == dir_ == "bool":
                return "bool"
            esperado = "bool"

        self._erro(no, f"o operador '{op}' exige operandos {esperado}, mas recebeu {esq} e {dir_}")
        return "erro"
