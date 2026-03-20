import re

# -------------------------------
# Tokenization
# -------------------------------
TOKEN_SPEC = [
    ('COMMENT', r'/\*.*?\*/'),
    ('SPACE',   r'\s+'),
    ('NUMBER',  r'\d+'),
    ('KEYWORD', r'\b(var|input|output)\b'),
    ('ID',      r'[A-Za-z_][A-Za-z0-9_]*'),
    ('OP',      r'[+\-*/^=]'),
    ('LPAREN',  r'\('),
    ('RPAREN',  r'\)'),
    ('DELIM',   r';'),
    ('OTHER',   r'.'),
]
token_pattern = re.compile('|'.join(f'(?P<{name}>{pattern})' for name, pattern in TOKEN_SPEC), re.DOTALL)

def tokenize(code):
    pos, n = 0, len(code)
    tokens, errors = [], []
    while pos < n:
        m = token_pattern.match(code, pos)
        if not m:
            errors.append(f"Illegal character at {pos}")
            pos += 1
            continue
        kind, text = m.lastgroup, m.group(m.lastgroup)
        pos = m.end()
        if kind in ('SPACE','COMMENT'):
            continue
        elif kind == 'OTHER':
            errors.append(f"Illegal token '{text}' at {pos}")
        else:
            tokens.append((kind, text))
    return tokens, errors

# -------------------------------
# Parse Tree Node
# -------------------------------
class Node:
    def __init__(self, kind, value=None, children=None):
        self.kind = kind
        self.value = value
        self.children = children or []

    def pretty(self, level=0):
        indent = "  " * level
        s = f"{indent}{self.kind}"
        if self.value is not None:
            s += f": {self.value}"
        for child in self.children:
            s += "\n" + child.pretty(level+1)
        return s

# -------------------------------
# Parser
# -------------------------------
class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.symbols = set()
        self.errors = []

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else ('EOF','')

    def consume(self, kind=None):
        tok = self.peek()
        if kind and tok[0] != kind:
            raise SyntaxError(f"Expected {kind}, got {tok}")
        self.pos += 1
        return tok

    def parse(self):
        stmts = []
        while self.pos < len(self.tokens):
            try:
                stmts.append(self.statement())
            except (SyntaxError, TypeError) as e:
                self.errors.append(str(e))
                break
        return Node('Program', children=stmts)

    def statement(self):
        tok = self.peek()
        if tok[0] == 'KEYWORD' and tok[1] == 'var':
            self.consume('KEYWORD')
            ident = self.consume('ID')[1]
            self.symbols.add(ident)
            self.consume('DELIM')
            return Node('Declare', ident)
        elif tok[0] == 'KEYWORD' and tok[1] == 'input':
            self.consume('KEYWORD')
            ident = self.consume('ID')[1]
            if ident not in self.symbols:
                raise TypeError(f"Undeclared variable {ident}")
            self.consume('DELIM')
            return Node('Input', ident)
        elif tok[0] == 'KEYWORD' and tok[1] == 'output':
            self.consume('KEYWORD')
            ident = self.consume('ID')[1]
            if ident not in self.symbols:
                raise TypeError(f"Undeclared variable {ident}")
            self.consume('DELIM')
            return Node('Output', ident)
        elif tok[0] == 'ID':
            ident = self.consume('ID')[1]
            if ident not in self.symbols:
                raise TypeError(f"Undeclared variable {ident}")
            self.consume('OP')  # '='
            expr = self.expr()
            self.consume('DELIM')
            return Node('Assign', ident, [expr])
        else:
            raise SyntaxError(f"Unexpected token {tok}")

    def expr(self):
        node = self.term()
        while self.peek()[1] in ('+','-'):
            op = self.consume('OP')[1]
            right = self.term()
            node = Node('BinOp', op, [node, right])
        return node

    def term(self):
        node = self.factor()
        while self.peek()[1] in ('*','/'):
            op = self.consume('OP')[1]
            right = self.factor()
            node = Node('BinOp', op, [node, right])
        return node

    def factor(self):
        node = self.primary()
        if self.peek()[1] == '^':
            op = self.consume('OP')[1]
            right = self.factor()
            node = Node('BinOp', op, [node, right])
        return node

    def primary(self):
        tok = self.peek()
        if tok[0] == 'NUMBER':
            return Node('Num', int(self.consume('NUMBER')[1]))
        elif tok[0] == 'ID':
            ident = self.consume('ID')[1]
            if ident not in self.symbols:
                raise TypeError(f"Undeclared variable {ident}")
            return Node('Var', ident)
        elif tok[0] == 'LPAREN':
            self.consume('LPAREN')
            node = self.expr()
            self.consume('RPAREN')
            return node
        else:
            raise SyntaxError(f"Unexpected token {tok}")

# -------------------------------
# Evaluator
# -------------------------------
def eval_expr(expr, env):
    if expr.kind == 'Num':
        return expr.value
    elif expr.kind == 'Var':
        return env.get(expr.value, 0)
    elif expr.kind == 'BinOp':
        op, left, right = expr.value, expr.children[0], expr.children[1]
        lval, rval = eval_expr(left, env), eval_expr(right, env)
        if op == '+': return lval + rval
        if op == '-': return lval - rval
        if op == '*': return lval * rval
        if op == '/': return lval // rval
        if op == '^': return lval ** rval
    return 0

def execute(ast):
    env = {}
    for stmt in ast.children:
        if stmt.kind == 'Declare':
            env[stmt.value] = 0
        elif stmt.kind == 'Assign':
            env[stmt.value] = eval_expr(stmt.children[0], env)
        elif stmt.kind == 'Input':
            val = int(input(f"Enter value for {stmt.value}: "))
            env[stmt.value] = val
        elif stmt.kind == 'Output':
            print(f"{stmt.value} = {env[stmt.value]}")
    return env

# -------------------------------
# Driver
# -------------------------------
def analyze_code(code):
    print("=== MINI COMPILER PIPELINE ===")
    print("\nSource Code:\n", code.strip())

    tokens, errors = tokenize(code)
    print("\n--- TOKENIZATION ---")
    if errors: print("Errors:", errors)
    print(tokens)

    print("\n--- LEXICAL ANALYSIS ---")
    for kind, text in tokens:
        print(f"<{kind}, {text}>")

    print("\n--- SYNTAX ANALYSIS ---")
    parser = Parser(tokens)
    ast = parser.parse()
    print(ast.pretty())

    print("\n--- TYPE CHECKING ---")
    if parser.errors:
        print("Errors:", parser.errors)
        return
    else:
        print("All variables declared before use. Types valid (integers).")

    print("\n--- EXECUTION ---")
    execute(ast)

# -------------------------------
# Interactive Multi-line Run
# -------------------------------
if __name__ == "__main__":
    try:
        print("Enter your mini-program (end each statement with ';').")
        print("Press Enter twice when finished.\n")
        lines = []
        while True:
            line = input()
            if line.strip() == "":
                break
            lines.append(line)
        user_code = "\n".join(lines)
        analyze_code(user_code)
    except Exception as e:
        print("Unexpected error:", e)
