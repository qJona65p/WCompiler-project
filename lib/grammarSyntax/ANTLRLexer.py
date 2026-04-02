import sys
from antlr4 import *
from W_ANTLRLexer import W_ANTLRLexer
from W_ANTLRParser import W_ANTLRParser
from W_ANTLRVisitor import W_ANTLRVisitor

import json

def main(argv):    
    input = FileStream(argv[1])
    lexer = W_ANTLRLexer(input)
    stream = CommonTokenStream(lexer)
    
    parser = W_ANTLRParser(stream)
    tree = parser.start()
    with open("tmp/tree.tmp", "w") as file:
        file.write(tree.toStringTree(recog=parser))
    if parser.getNumberOfSyntaxErrors() > 0:
        # Lexico y Sintactico
        errors = []
        errors.append({
                    "type": "SyntaxError",
                    "message": "'break' outside loop",
                    "line": 0,
                    "column": 0
                })
        
        print(parser)
        
        print("syntax errors")
    else:
        # Semantico

        visitor = W_ANTLRVisitor()
        visitor.visit(tree)
        #print(visitor.symbolTable)
        with open("tmp/symbols.tmp", "w") as file:
            json.dump(visitor.symbolTable, file, ensure_ascii=False, indent=4)
        with open("tmp/errorLog.tmp", "w") as file:
            json.dump(visitor.errors, file, ensure_ascii=False, indent=4)
            
        warnings = visitor.checkUnusedSymbols()
        if len(warnings) > 0:
            print(warnings)

if __name__ == '__main__':
    main(sys.argv)