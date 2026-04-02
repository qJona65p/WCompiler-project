# Generated from C:/Users/super/Downloads/Compilador/lib/grammarSyntax/W_ANTLR.ebnf by ANTLR 4.13.2
from antlr4 import *
try:
    from .W_ANTLRParser import W_ANTLRParser
except:
    from W_ANTLRParser import W_ANTLRParser

# This class defines a complete generic visitor for a parse tree produced by W_ANTLRParser.
class W_ANTLRVisitor(ParseTreeVisitor):
    def __init__(self):
        super().__init__()
        self.symbolTable = {
            "global": {
                "symbols": {}, 
                "child_scopes": [],
                "parent": None
                }
            }
        self.currentScope = "global"
        self.scopeStack = ["global"]
        self.errors = []
        
        self.functionType = None
        self.scopeCount = 0
    
    def enterScope(self, name=None):
        self.scopeCount += 1
        scopeName = name or f"scope_{self.scopeCount}"
        
        self.symbolTable[scopeName] = {
            "symbols": {},
            "child_scopes": [],
            "parent": self.currentScope
        }
        
        self.symbolTable[self.currentScope]["child_scopes"].append(scopeName)
        self.scopeStack.append(scopeName)
        self.currentScope = scopeName
        return scopeName
        
    def exitScope(self):
        if len(self.scopeStack) > 1:
            self.scopeStack.pop()
            self.currentScope = self.scopeStack[-1]
            
    def addSymbol(self, name, type, category, ctx, initialized=False, parameters=None):
        if name in self.symbolTable[self.currentScope]["symbols"]:
            self.errors.append({
                "type": "RedeclarationError",
                "message": f"'{name}' already declared in this scope",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
            return False

        symbolInfo = {
            "type": type,
            "category": category,
            "declared_at": {"line": ctx.start.line, "column": ctx.start.column},
            "uses" : 0,
            "initialized": initialized
        }
        if parameters is not None:
            symbolInfo["parameters"] = parameters
        self.symbolTable[self.currentScope]["symbols"][name] = symbolInfo
        return True
    
    def findSymbol(self, name):
        current = self.currentScope
        while current:
            if name in self.symbolTable[current]["symbols"]:
                return self.symbolTable[current]["symbols"][name]
            current = self.symbolTable[current]["parent"]
        return None

    def getSymbolType(self, name):
        symbol = self.findSymbol(name)
        return symbol["type"] if symbol else None

    def getExpressionType(self, expr_ctx):
        return self.visit(expr_ctx)

    # Visit a parse tree produced by W_ANTLRParser#operation.
    def visitOperation(self, ctx:W_ANTLRParser.OperationContext):
        left_type = self.getExpressionType(ctx.data(0))
        right_type = self.getExpressionType(ctx.data(1))
        
        if left_type != right_type:
            self.errors.append({
                "type": "TypeMismatchError",
                "message": f"Operation between {left_type} and {right_type}",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
            return "error"
        
        return left_type

    # Visit a parse tree produced by W_ANTLRParser#boolean_expression.
    def visitBoolean_expression(self, ctx:W_ANTLRParser.Boolean_expressionContext):
        op = ctx.boolean_operators().getText()
        print(op)
        if not op:
            print("qa")
            return
        left_type = self.getExpressionType(ctx.data(0))
        right_type = self.getExpressionType(ctx.data(1))
        
        # Logical
        if op in ["AND", "OR", "NOT"]:
            if left_type != "BOOLEAN" or (op != "NOT" and right_type != "BOOLEAN"):
                self.errors.append({
                    "type": "TypeMismatchError",
                    "message": f"Boolean operator {op} applied to non-boolean operands",
                    "line": ctx.start.line,
                    "column": ctx.start.column
                })
                return "error"
        # Relational
        else:
            if left_type not in ['INT', 'FLOAT'] or right_type not in ['INT', 'FLOAT']:
                self.errors.append({
                    "type": "TypeMismatchError",
                    "message": f"Operator '{op}' requires numeric operands",
                    "line": ctx.start.line,
                        "column": ctx.start.column
                })
        return "BOOLEAN"

    # Visit a parse tree produced by W_ANTLRParser#declaration.
    def visitDeclaration(self, ctx:W_ANTLRParser.DeclarationContext):
        declared_type = self.visit(ctx.data_type())
        assignment = ctx.assignment()
        expr = ctx.expression()
        
        if assignment:
            # Declaration and assignment
            var_name = assignment.name().getText()
            value_type = self.getExpressionType(assignment.data())
            
            if declared_type != value_type:
                self.errors.append({
                    "type": "TypeMismatchError",
                    "message": f"Cannot initialize {declared_type} '{var_name}' with {value_type} value ",
                    "line": ctx.start.line,
                    "column": ctx.start.column
                })
                
            self.addSymbol(var_name, declared_type, 'variable', ctx, initialized=True)
        
        elif expr:
            # Declaration and expression
            var_name = expr.name().getText()
            expr_type = self.getExpressionType(expr.operation())
            
            if declared_type != expr_type:
                self.errors.append({
                    "type": "TypeMismatchError",
                    "message": f"Cannot initialize {declared_type} '{var_name}' with {expr_type} expression",
                    "line": ctx.start.line,
                    "column": ctx.start.column
                })
            
            self.addSymbol(var_name, declared_type, "variable", ctx, initialized=True)
        
        else:
            # Simple declaration
            var_name = ctx.name().getText()
            self.addSymbol(var_name, declared_type, "variable", ctx)
    
        return self.visitChildren(ctx)

    # Visit a parse tree produced by W_ANTLRParser#assignment.
    def visitAssignment(self, ctx:W_ANTLRParser.Assignment_operatorsContext):
        var_name = ctx.name().getText()
        expr_type = self.getExpressionType(ctx.data())
        var_info = self.findSymbol(var_name)
        
        if not var_info:
            self.errors.append({
                "type": "UndeclaredError",
                "message": f"Variable '{var_name}' not declared",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
        elif var_info['type'] != expr_type:
            self.errors.append({
                "type": "TypeMismatchError",
                "message": f"Cannot assign {expr_type} to {var_info['type']} '{var_name}'",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
        return self.visitChildren(ctx)

    # Visit a parse tree produced by W_ANTLRParser#block.
    def visitBlock(self, ctx:W_ANTLRParser.BlockContext):
        # Get rule index directly from the parser attached to the context
        function_rule_index = ctx.parser.RULE_function_stmt
        
        # Check parent context using rule index comparison
        if ctx.parentCtx is None or ctx.parentCtx.getRuleIndex() != function_rule_index:
            self.enterScope()
            result = self.visitChildren(ctx)
            self.exitScope()
            return result
        return self.visitChildren(ctx)

    # Visit a parse tree produced by W_ANTLRParser#function_stmt.
    def visitFunction_stmt(self, ctx:W_ANTLRParser.Function_stmtContext):
        return_type = self.visit(ctx.data_type())
        func_name = ctx.name().getText()
        params = []
        
        # Add function to current scope
        self.addSymbol(func_name, return_type, 'function', ctx, initialized=False, parameters=params)
        
        # Enter function scope
        self.enterScope(name=func_name)
        previous_function_type = self.functionType
        self.functionType = return_type
        
        # Process parameters
        if ctx.parameters():
            for param in ctx.parameters().parameter():
                param_type = self.visit(param.data_type())
                param_name = param.name().getText()
                params.append(param_type)
                self.addSymbol(param_name, param_type, 'parameter', param)
        
        # Visit function body
        self.visit(ctx.block())
        
        # Exit function scope
        self.exitScope()
        self.functionType = previous_function_type
        return

    # Visit a parse tree produced by W_ANTLRParser#call_function.
    def visitCall_function(self, ctx:W_ANTLRParser.Call_functionContext):
        func_name = ctx.name().getText()
        func_symbol = self.findSymbol(func_name)
        
        if not func_symbol or func_symbol['category'] != 'function':
            self.errors.append({
                "type": "UndeclaredError",
                "message": f"Function '{func_name}' not declared",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
            return
        
        # Check argument types
        expected_params = func_symbol.get('parameters', [])
        args = ctx.arguments().data() if ctx.arguments() else []
        arg_types = [self.getExpressionType(arg) for arg in args]
        
        if len(arg_types) != len(expected_params):
            self.errors.append({
                "type": "ArgumentError",
                "message": f"Expected {len(expected_params)} arguments, got {len(arg_types)}",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
        else:
            for i, (exp, act) in enumerate(zip(expected_params, arg_types)):
                if exp != act:
                    self.errors.append({
                        "type": "TypeMismatchError",
                        "message": f"Argument {i+1}: expected {exp}, got {act}",
                        "line": ctx.arguments().expression(i).start.line,
                        "column": ctx.arguments().expression(i).start.column
                    })
        return self.visitChildren(ctx)

    # Visit a parse tree produced by W_ANTLRParser#return_stmt.
    def visitReturn_stmt(self, ctx:W_ANTLRParser.Return_stmtContext):
        if self.functionType is None:
            self.errors.append({
                "type": "ReturnOutsideFunctionError",
                "message": "Return statement outside function",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
            return
        
        data_type = self.getExpressionType(ctx.data()) if ctx.data() else 'void'
        
        if data_type != self.functionType and self.functionType != 'VOID':
            self.errors.append({
                "type": "TypeMismatchError",
                "message": f"Return type {data_type} does not match function type {self.functionType}",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
        return self.visitChildren(ctx)
    
    # Visit a parse tree produced by W_ANTLRParser#data_type.
    def visitData_type(self, ctx:W_ANTLRParser.Data_typeContext):
        return ctx.getText().upper()
    
    # Visit a parse tree produced by W_ANTLRParser#name.
    def visitName(self, ctx:W_ANTLRParser.NameContext):
        return ctx.getText()
    
    # Visit a parse tree produced by W_ANTLRParser#data.
    def visitData(self, ctx:W_ANTLRParser.DataContext):
        if ctx.int_():
            return "INT"
        elif ctx.float_():
            return "FLOAT"
        elif ctx.boolean():
            return "BOOLEAN"
        elif ctx.str_():
            return "STRING"
        elif ctx.name():
            var_name = ctx.name().getText()
            symbol = self.findSymbol(var_name)
            return symbol["type"] if symbol else "unknown"
        return "unknown"

    # Visit a parse tree produced by W_ANTLRParser#int.
    def visitInt(self, ctx:W_ANTLRParser.IntContext):
        return "INT"

    # Visit a parse tree produced by W_ANTLRParser#float.
    def visitFloat(self, ctx:W_ANTLRParser.FloatContext):
        return "FLOAT"

    # Visit a parse tree produced by W_ANTLRParser#boolean.
    def visitBoolean(self, ctx:W_ANTLRParser.BooleanContext):
        return "BOOLEAN"

    # Visit a parse tree produced by W_ANTLRParser#str.
    def visitStr(self, ctx:W_ANTLRParser.StrContext):
        return "STRING"

    # Keep default behavior for unmodified nodes
    def visitChildren(self, node):
        return super().visitChildren(node)

del W_ANTLRParser