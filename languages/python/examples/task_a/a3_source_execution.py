
# Task A3: Source-Code Execution Process
# WIF3010 - MPLab Group 4
# Member 2

import tokenize
import io
import ast
import dis

source_code = "total = 5 + 7"

# Display Python source code
print("=== Python Source Code ===")
print(source_code)

# Lexical analysis
print("\n=== Lexical Analysis ===")

tokens = tokenize.generate_tokens(
    io.StringIO(source_code).readline
)

for token in tokens:
    print(tokenize.tok_name[token.type], token.string)

# Syntax analysis and AST generation
print("\n=== Abstract Syntax Tree ===")

tree = ast.parse(source_code)
print(ast.dump(tree, indent=4))

# Bytecode compilation
print("\n=== Bytecode Compilation ===")

compiled_code = compile(tree, "<string>", "exec")
dis.dis(compiled_code)

# Program execution
print("\n=== Program Execution ===")

namespace = {}
exec(compiled_code, namespace)

print("The sum is:", namespace["total"])
