# MiniLang: analisador léxico, sintático e semântico

Trabalho da disciplina **Aspectos Operacionais** (UNIFOR), Atividade 3: *analisador sintático e semântico com geradores de código*.

Este projeto lê um programa escrito em uma mini-linguagem criada por mim, a **MiniLang**, e faz três coisas:

1. separa o código em tokens (análise **léxica**);
2. confere se a estrutura obedece a uma gramática livre de contexto e monta a **árvore sintática** (análise **sintática**);
3. confere escopos, tipos e variáveis não declaradas, preenchendo a **tabela de símbolos** (análise **semântica**).

No final, ele mostra a árvore, a tabela de símbolos e todos os erros encontrados, cada um com **linha e coluna**.

Foi feito em **Python** com o **PLY** (*Python Lex-Yacc*), o equivalente em Python do par JFlex + JCup (ou Flex + Bison). Os tokens e a gramática são descritos em arquivos de especificação, e a biblioteca gera o analisador a partir deles.

## Como rodar

Precisa de Python 3.8 ou superior. A única dependência é o PLY.

```bash
pip install -r requirements.txt

# analisar um arquivo
python main.py exemplos/valido_01_basico.mini

# rodar os 10 testes automáticos
python testes.py
```

O `main.py` termina com código `0` quando o programa analisado é válido e com código `1` quando há algum erro. O `testes.py` deve terminar com `10/10 testes passaram.`

## A linguagem

| Elemento | Como é na MiniLang |
|---|---|
| Tipos | `int`, `float` e `bool` (literais `10`, `2.5`, `true`, `false`) |
| Declaração | `int x;` ou `int x = expressão;` |
| Atribuição | `x = expressão;` |
| Aritmética | `+  -  *  /  %` e o menos unário |
| Comparação e lógica | `<  >  <=  >=  ==  !=  &&  \|\|  !` |
| Condicional | `if (cond) { ... }` com `else { ... }` ou `else if (cond) { ... }` |
| Repetição | `while (cond) { ... }` |
| Bloco | `{ ... }`, que abre um novo escopo |
| Comentário | `// até o fim da linha` |

Decisões de projeto:

- o corpo de `if` e `while` é sempre um bloco com chaves (isso elimina o problema do "else pendente");
- `int` pode ser guardado em `float`, mas `float` não pode ser guardado em `int`;
- `int / int` resulta em `int`;
- o valor inicial é avaliado antes de a variável existir, então `int x = x + 1;` acusa que `x` não foi declarada;
- o mesmo nome pode ser reutilizado em um escopo interno (a variável de dentro "esconde" a de fora).

## Verificações semânticas

| Regra | O que verifica |
|---|---|
| R1 | Toda variável usada ou atribuída precisa estar declarada e visível no escopo atual |
| R2 | Não declarar o mesmo nome duas vezes no mesmo escopo |
| R3 | Controle de escopo: cada bloco abre um escopo e suas variáveis somem ao fechar |
| R4 | Declaração e atribuição exigem tipos compatíveis (só `int` → `float` é permitido) |
| R5 | Operadores aritméticos exigem operandos numéricos; `%` exige `int` |
| R6 | `<  >  <=  >=` exigem numéricos; `==  !=` exigem ambos numéricos ou ambos `bool` |
| R7 | `&&`, `\|\|` e `!` exigem operandos `bool` |
| R8 | A condição de `if` e `while` precisa ser `bool` |
| R9 | O menos unário exige operando numérico |

## Exemplo de execução

Programa (`exemplos/invalido_semantico_03_escopo.mini`), em que `temp` é usada fora do bloco onde foi declarada:

```
  1 | int total = 0;
  2 | if (total == 0) {
  3 |     int temp = 5;
  4 |     total = total + temp;
  5 | }
  6 | total = total + temp;
```

Trecho da saída:

```
TABELA DE SÍMBOLOS
+-------+------+---------+-------+--------------+
| Nome  | Tipo | Escopo  | Nível | Declarada em |
+-------+------+---------+-------+--------------+
| total | int  | global  | 0     | 1:5          |
| temp  | int  | bloco 1 | 1     | 3:9          |
+-------+------+---------+-------+--------------+

ERROS
[SEMÂNTICO] linha 6, coluna 17: variável 'temp' não foi declarada

Resultado: programa INVÁLIDO (1 erro(s))
```

Já a árvore sintática do programa `exemplos/valido_03_escopo.mini`, em que o nome `x` aparece em três escopos diferentes, fica assim (cada expressão mostra o tipo calculado):

```
Programa
├── Declaração int x
│   └── valor inicial: Inteiro 1 : int
├── Bloco
│   ├── Declaração float x
│   │   └── valor inicial: Real 2.5 : float
│   ├── Atribuição x
│   │   └── valor: Operação binária '*' : float
│   │       ├── esq: Variável x : float
│   │       └── dir: Inteiro 2 : int
│   └── Bloco
│       └── Declaração bool x
│           └── valor inicial: Booleano true : bool
└── Atribuição x
    └── valor: Operação binária '+' : int
        ├── esq: Variável x : int
        └── dir: Inteiro 1 : int
```

## Fases do analisador

Cada fase só roda se a anterior terminou sem erros. Assim, um caractere inválido não vira um erro sintático "fantasma", e uma árvore quebrada não gera reclamações semânticas sem sentido.

```
código-fonte  →  análise léxica  →  análise sintática  →  análise semântica  →  árvore + tabela de símbolos
                       ↓                    ↓                      ↓
                                  relatório de erros (com linha e coluna)
```

## Arquivos

| Arquivo | Papel |
|---|---|
| `lexico.py` | Especificação do analisador léxico (tokens e expressões regulares). Faz o papel do arquivo `.flex` |
| `sintatico.py` | Gramática da MiniLang e ações que montam a árvore. Faz o papel do arquivo `.cup` |
| `arvore.py` | Nós da árvore sintática e função que desenha a árvore |
| `semantico.py` | Tabela de símbolos e análise semântica |
| `main.py` | Programa principal: roda as três fases e imprime árvore, tabela de símbolos e erros |
| `testes.py` | Roda os exemplos e confere o resultado esperado |
| `exemplos/` | 10 programas de teste: 3 válidos e 7 inválidos |
| `requirements.txt` | Dependência do projeto (`ply==3.11`) |

## Testes

A pasta `exemplos/` tem 3 programas válidos e 7 inválidos, que cobrem os três tipos de erro:

| Arquivo | O que testa |
|---|---|
| `valido_01_basico` | Declarações, expressões aritméticas e lógicas, promoção `int` → `float` |
| `valido_02_controle` | `while`, `if / else if / else` e variável local de bloco |
| `valido_03_escopo` | Mesmo nome em escopos aninhados |
| `invalido_lexico` | Caracteres `@` e `&` isolado |
| `invalido_sintatico_01_ponto_virgula` | Falta `;` no fim de uma declaração |
| `invalido_sintatico_02_parenteses` | Falta `)` na condição do `while` |
| `invalido_sintatico_03_chave` | Falta `}` (arquivo termina antes da hora) |
| `invalido_semantico_01_declaracao` | Variável não declarada (2 vezes) e declarada duas vezes |
| `invalido_semantico_02_tipos` | Tipos incompatíveis, condições não booleanas e operadores inválidos |
| `invalido_semantico_03_escopo` | Variável de um bloco usada depois que o bloco fechou |

## Autor

Paulo Afonso Saraiva, Universidade de Fortaleza (UNIFOR).
