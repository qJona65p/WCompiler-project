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
            
    def addSymbol(self, name, type, category, ctx, initialized=False, parameters=None, extras=None):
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
            "initialized": initialized,
            "extras": extras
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
        if expr_ctx is None:
            return None
        
        # Si es una operación aritmética
        if hasattr(expr_ctx, 'arithmetic_operators') and expr_ctx.arithmetic_operators():
            return self.visitOperation(expr_ctx)
        
        # Si es una expresión booleana
        if hasattr(expr_ctx, 'boolean_operators') and expr_ctx.boolean_operators():
            return self.visitBoolean_expression(expr_ctx)
        
        # Si es un acceso a estructura o array
        if hasattr(expr_ctx, 'structure_access') and expr_ctx.structure_access():
            struct_name = expr_ctx.structure_access().name(0).getText()
            member_name = expr_ctx.structure_access().name(1).getText()
            struct_info = self.findSymbol(struct_name)
            
            if not struct_info or struct_info['category'] != 'struct':
                return "error"
            
            # Buscar el tipo del miembro
            try:
                idx = struct_info['extras']['names'].index(member_name)
                return struct_info['extras']['types'][idx]
            except (ValueError, KeyError):
                return "error"
        
        if hasattr(expr_ctx, 'brackets_access') and expr_ctx.brackets_access():
            array_name = expr_ctx.brackets_access().name().getText()
            array_info = self.findSymbol(array_name)
            
            if not array_info:
                return "error"
            
            # El tipo de un elemento de array es el tipo del array
            if array_info['category'] == 'array':
                return array_info['type']
            # Para un diccionario necesitaríamos conocer el tipo de valor
            elif array_info['category'] == 'dict':
                return "ANY"  # Podría mejorarse para inferir el tipo si todos los valores son del mismo tipo
            
            return "error"
        
        # Si es un dato simple
        if hasattr(expr_ctx, 'getText'):
            # Intentar determinar el tipo basándose en la forma del texto
            text = expr_ctx.getText()
            
            # Verificar si es una llamada a función
            if '(' in text and ')' in text:
                func_name = text.split('(')[0]
                func_info = self.findSymbol(func_name)
                return func_info['type'] if func_info else "undeclared"
            
            # Verificar si es un nombre (variable)
            if expr_ctx.name and expr_ctx.name():
                var_name = expr_ctx.name().getText()
                symbol = self.findSymbol(var_name)
                return symbol['type'] if symbol else "undeclared"
            
            # Verificar literales
            if text == "TRUE" or text == "FALSE":
                return "BOOLEAN"
            if text.startswith('"') and text.endswith('"'):
                return "STRING"
            if '.' in text and all(c.isdigit() or c == '.' or c == '-' for c in text):
                return "FLOAT"
            if text.isdigit() or (text.startswith('-') and text[1:].isdigit()):
                return "INT"
        
        return self.visit(expr_ctx)

    def checkUnusedSymbols(self):
        warnings = []
        for scope in self.symbolTable.values():
            for name, symbol in scope["symbols"].items():
                if symbol["category"] in ["variable", "parameter"] and symbol["uses"] == 0:
                    warnings.append(f"Warning: Unused symbol '{name}', line {symbol["declared_at"]["line"]}.{symbol["declared_at"]["column"]}")
        return warnings
    
    # Visit a parse tree produced by W_ANTLRParser#operation.
    def visitOperation(self, ctx:W_ANTLRParser.OperationContext):
        left_type = self.getExpressionType(ctx.data(0))
        right_type = self.getExpressionType(ctx.data(1))
        
        # Get operator from either arithmetic or boolean context
        arithmetic_op = ctx.arithmetic_operators()
        boolean_op = ctx.boolean_operators()
        operator = arithmetic_op.getText() if arithmetic_op else boolean_op.getText()
        
        if left_type in ["undeclared", "error"] or right_type in ["undeclared", "error"]:
            return "error"

        result_type = "error"
        is_arithmetic = bool(arithmetic_op)

        if is_arithmetic:
            # Handle arithmetic operators
            if operator == "ADD":
                # String concatenation logic
                if "STRING" in (left_type, right_type):
                    if {left_type, right_type} != {"STRING"}:
                        invalid_type = right_type if left_type == "STRING" else left_type
                        self.errors.append({
                            "type": "TypeError",
                            "message": f"Cannot concatenate STRING with {invalid_type}",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                        return "error"
                    
                    result_type = "STRING"
                else:
                    # Regular numeric addition
                    if left_type not in ["INT", "FLOAT"] or right_type not in ["INT", "FLOAT"]:
                        self.errors.append({
                            "type": "TypeError",
                            "message": f"Operator '{operator}' requires numeric operands",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                        return "error"
                    result_type = "FLOAT" if "FLOAT" in (left_type, right_type) else "INT"

            elif operator == "MUL":
                # String replication or numeric multiplication
                if ("STRING" in (left_type, right_type) and "INT" in (left_type, right_type)):
                    result_type = "STRING"
                else:
                    if left_type not in ["INT", "FLOAT"] or right_type not in ["INT", "FLOAT"]:
                        self.errors.append({
                            "type": "TypeError",
                            "message": f"Operator '{operator}' requires numeric operands",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                        return "error"
                    result_type = "FLOAT" if "FLOAT" in (left_type, right_type) else "INT"

            elif operator in ["SUB", "DIV", "IDIV", "MOD", "POWER"]:
                # Numeric-only operations
                if left_type not in ["INT", "FLOAT"] or right_type not in ["INT", "FLOAT"]:
                    self.errors.append({
                        "type": "TypeError",
                        "message": f"Operator '{operator}' requires numeric operands",
                        "line": ctx.start.line,
                        "column": ctx.start.column
                    })
                    return "error"
                if operator in ["DIV", "IDIV"]:
                    # Verificar division entre 0
                    pass
                result_type = "FLOAT" if operator == "DIV" or "FLOAT" in (left_type, right_type) else "INT"

        else:
            # Handle boolean/relational operators
            if operator in ["AND", "OR"]:
                # Logical operators
                if left_type != "BOOLEAN" or right_type != "BOOLEAN":
                    self.errors.append({
                        "type": "TypeError",
                        "message": f"Operator '{operator}' requires BOOLEAN operands",
                        "line": ctx.start.line,
                        "column": ctx.start.column
                    })
                    return "error"
                result_type = "BOOLEAN"
            else:
                # Relational operators (==, !=, <, >, etc.)
                # Allow numeric comparisons between INT/FLOAT
                if left_type != right_type and not (
                    {left_type, right_type} <= {"INT", "FLOAT"}
                ):
                    self.errors.append({
                        "type": "TypeError",
                        "message": f"Cannot compare {left_type} and {right_type}",
                        "line": ctx.start.line,
                        "column": ctx.start.column
                    })
                    return "error"
                result_type = "BOOLEAN"

        # Track variable usage
        for data_ctx in [ctx.data(0), ctx.data(1)]:
            if data_ctx.name():
                symbol = self.findSymbol(data_ctx.name().getText())
                if symbol:
                    symbol["uses"] += 1

        return result_type

    # Visit a parse tree produced by W_ANTLRParser#boolean_expression.
    def visitBoolean_expression(self, ctx:W_ANTLRParser.Boolean_expressionContext):
        try:
            op = ctx.boolean_operators().getText()
        except:
            op = None
        if not op:
            try:
                name = ctx.name().getText()
                info = self.findSymbol(name)
                if info == None:
                    # Variable no declarada
                    self.errors.append({
                        "type": "NameError",
                        "message": f"Name {name} is not defined in this scope",
                        "line": ctx.start.line,
                        "column": ctx.start.column
                    })
                    return "undefined"
                else:
                    # Verificar que sea booleano
                    if info["type"] != "BOOLEAN":
                        self.errors.append({
                            "type": "TypeError",
                            "message": f"Variable {name} is not BOOLEAN",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                        return info["type"]
                    elif not info["initialized"]:
                        self.errors.append({
                            "type": "ValueError",
                            "message": f"Variable {name} is not initialized",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                        return "NULL"
                    else:
                        return "BOOLEAN"
            except:
                pass
            return "error"
        left_type = self.getExpressionType(ctx.data(0))
        right_type = self.getExpressionType(ctx.data(1))
        
        # Logical
        if op in ["AND", "OR", "NOT"]:
            if left_type != "BOOLEAN" or (op != "NOT" and right_type != "BOOLEAN"):
                self.errors.append({
                    "type": "TypeError",
                    "message": f"Boolean operator {op} applied to non-boolean operands",
                    "line": ctx.start.line,
                    "column": ctx.start.column
                })
                return "error"
        # Relational
        else:
            if left_type not in ['INT', 'FLOAT'] or right_type not in ['INT', 'FLOAT']:
                self.errors.append({
                    "type": "TypeError",
                    "message": f"Operator '{op}' requires numeric operands",
                    "line": ctx.start.line,
                        "column": ctx.start.column
                })
                return "error"
                
        if ctx.data(0).name():
            leftSymbol = self.findSymbol(ctx.data(0).getText())
            leftSymbol["uses"] += 1
        if ctx.data(1).name():
            rightSymbol = self.findSymbol(ctx.data(1).getText())
            rightSymbol["uses"] += 1
        return "BOOLEAN"

    # Visit a parse tree produced by W_ANTLRParser#declaration.
    def visitDeclaration(self, ctx:W_ANTLRParser.DeclarationContext):
        if ctx.data_type():
            declared_type = self.visit(ctx.data_type())
            
            if ctx.assignment():
                assignment = ctx.assignment()
                var_name = assignment.name().getText()
                value_type = self.getExpressionType(assignment.data())
                
                
                if declared_type != value_type:
                    if value_type == "undeclared":
                        self.errors.append({
                            "type": "UndeclaredError",
                            "message": f"Function '{assignment.data().getText()}' not declared in this scope",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                    if not (declared_type in ["FLOAT", "INT"] and value_type in ["FLOAT", "INT"]):
                        self.errors.append({
                            "type": "TypeError",
                            "message": f"Cannot initialize {declared_type} '{var_name}' with {value_type} value ",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                if assignment.data().name():
                    value_symbol = self.findSymbol(assignment.data().getText())
                    if value_symbol:
                        value_symbol["uses"] += 1
                    else:
                        self.errors.append({
                            "type": "UndeclaredError",
                            "message": f"Variable '{assignment.data().getText()}' not declared",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                
                self.addSymbol(var_name, declared_type, 'variable', ctx, initialized=True)
            
            elif ctx.expression():
                expr = ctx.expression()
                var_name = expr.name().getText()
                expr_type = self.getExpressionType(expr.operation())
                
                if declared_type != expr_type:
                    self.errors.append({
                        "type": "TypeError",
                        "message": f"Cannot initialize {declared_type} '{var_name}' with {expr_type} expression",
                        "line": ctx.start.line,
                        "column": ctx.start.column
                    })
                
                if expr.operation().data(0).name():
                    value_symbol = self.findSymbol(expr.operation().data(0).getText())
                    if value_symbol:
                        value_symbol["uses"] += 1
                    else:
                        self.errors.append({
                            "type": "UndeclaredError",
                            "message": f"Variable '{expr.operation().data(0).getText()}' not declared",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                if expr.operation().data(1).name():
                    value_symbol = self.findSymbol(expr.operation().data(1).getText())
                    if value_symbol:
                        value_symbol["uses"] += 1
                    else:
                        self.errors.append({
                            "type": "UndeclaredError",
                            "message": f"Variable '{expr.operation().data(1).getText()}' not declared",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                self.addSymbol(var_name, declared_type, "variable", ctx, initialized=True)
            
            else:
                # Simple declaration
                var_name = ctx.name().getText()
                self.addSymbol(var_name, declared_type, "variable", ctx)
        else:
            if ctx.array_def():
                array = ctx.array_def()
                data_type = array.data_type().getText()
                var_name = array.name().getText()
                
                elements = array.data()
                
                element_values = []
                for element in elements:
                    element_type = self.getExpressionType(element)
                    element_values.append(element.getText())
                    
                    if element_type != data_type:
                        self.errors.append({
                            "type": "TypeError",
                            "message": f"Type of element '{element.getText()}' ({element_type}) not matching array '{var_name}' ({data_type}) type",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        }) 
                    if element.name():
                        symbol = self.findSymbol(element.name().getText())
                        if not symbol:
                            self.errors.append({
                                "type": "UndeclaredError",
                                "message": f"Variable '{element.name().getText()}' not declared",
                                "line": ctx.start.line,
                                "column": ctx.start.column
                            })
                        else:
                            symbol["uses"] += 1

                self.addSymbol(var_name, data_type, "array", ctx, initialized=True, 
                               extras={
                                   "length": len(elements),
                                   "values": element_values
                               })
                
            elif ctx.dictionary_def():
                dict = ctx.dictionary_def()
                var_name = dict.name().getText()
                
                elements = dict.dictionary_element()
                
                key_values = []
                values = []
                
                for element in elements:
                    key = element.data(0)
                    key_value = key.getText()
                    value = element.data(1)
                    
                    if key.name():
                        symbol = self.findSymbol(key.name().getText())
                        if symbol:
                            key_type = symbol["type"]
                            symbol["uses"] += 1
                        else:
                            self.errors.append({
                                "type": "UndeclaredError",
                                "message": f"Variable '{key.name().getText()}' not declared",
                                "line": ctx.start.line,
                                "column": ctx.start.column
                            })
                    else:
                        key_type = self.getExpressionType(key)
                        
                    if key_type not in ["INT", "STRING"]:
                        self.errors.append({
                            "type": "KeyError",
                            "message": f"Key '{key.getText()}' ({key_type}) not a valid key type ('INT', 'STRING')",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                    if key_value in key_values:
                        self.errors.append({
                            "type": "DuplicateKeyError",
                            "message": f"Key '{key.getText()}' is already in use",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                        
                    if value.name():
                        symbol = self.findSymbol(value.name().getText())
                        if symbol:
                            symbol["uses"] += 1
                        else:
                            self.errors.append({
                                "type": "UndeclaredError",
                                "message": f"Variable '{value.name().getText()}' not declared",
                                "line": ctx.start.line,
                                "column": ctx.start.column
                            })
                    key_values.append(key_value)
                    values.append(value.getText())
                
                self.addSymbol(var_name, "dict", "dict", ctx, initialized=True,
                               extras={
                                   "length": len(elements),
                                   "keys": key_values,
                                   "values": values
                               })
                    
            elif ctx.structure_def():
                struct = ctx.structure_def()
                var_name = struct.name().getText()
                
                members = struct.declaration()
                
                member_types = []
                member_names = []
                
                for member in members:
                    data_type = member.data_type().getText()
                    member_name = member.name().getText()
                    
                    if member_name in member_names:
                        self.errors.append({
                            "type": "NameError",
                            "message": f"Name '{member_name}' is already defined in this scope",
                            "line": ctx.start.line,
                            "column": ctx.start.column
                        })
                        
                    member_types.append(data_type)
                    member_names.append(member_name)
                self.addSymbol(var_name, "struct", "struct", ctx, initialized=True,
                               extras={
                                   "length": len(members),
                                   "types": member_types,
                                   "names": member_names
                               })

    # Visit a parse tree produced by W_ANTLRParser#assignment.
    def visitAssignment(self, ctx:W_ANTLRParser.Assignment_operatorsContext):
        var_name = ctx.name().getText()
        operator = ctx.assignment_operators().getText()
        expr_type = self.getExpressionType(ctx.data())
        var_info = self.findSymbol(var_name)
        
        if not var_info:
            self.errors.append({
                "type": "UndeclaredError",
                "message": f"Variable '{var_name}' not declared",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
            return self.visitChildren(ctx)
        
        # Comprobar si la variable es una constante
        if var_info['type'] == "CONST" and var_info['initialized']:
            self.errors.append({
                "type": "ConstError",
                "message": f"Cannot reassign constant '{var_name}'",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
            return self.visitChildren(ctx)
        
        if operator != 'EQUAL':
            # Verificar operadores específicos para cada tipo
            if var_info['type'] == "STRING":
                if operator not in ["PLUS_EQUAL", "MUL_EQUAL"]:
                    self.errors.append({
                        "type": "TypeError",
                        "message": f"Operator '{operator}' not compatible with STRING",
                        "line": ctx.start.line,
                        "column": ctx.start.column
                    })
                if expr_type == "INT" and operator == "PLUS_EQUAL":
                    self.errors.append({
                        "type": "TypeError",
                        "message": f"Operator '{operator}' must have STRING value, got {expr_type}",
                        "line": ctx.start.line,
                        "column": ctx.start.column
                    })
                if expr_type == "STRING" and operator == "MUL_EQUAL":
                    self.errors.append({
                        "type": "TypeError",
                        "message": f"Operator '{operator}' must have INT value, got {expr_type}",
                        "line": ctx.start.line,
                        "column": ctx.start.column
                    })
            elif var_info['type'] not in ['INT', 'FLOAT']:
                self.errors.append({
                    "type": "TypeError",
                    "message": f"Operator '{operator}' requires numeric types",
                    "line": ctx.start.line,
                    "column": ctx.start.column
                })
                
            # Verificar compatibilidad entre tipos para operaciones numéricas
            if var_info['type'] == "STRING":
                pass
            elif var_info['type'] == 'INT' and expr_type == 'FLOAT':
                self.errors.append({
                    "type": "TypeError",
                    "message": f"Cannot apply '{operator}' to INT with FLOAT value",
                    "line": ctx.start.line,
                    "column": ctx.start.column
                })
            elif var_info['type'] != expr_type and not (var_info['type'] == 'FLOAT' and expr_type == 'INT'):
                self.errors.append({
                    "type": "TypeError",
                    "message": f"Types for '{operator}' must match: {var_info['type']} and {expr_type}",
                    "line": ctx.start.line,
                    "column": ctx.start.column
                })
                
        if operator == 'EQUAL':
            if var_info['type'] != expr_type:
                # Permitir asignar INT a FLOAT
                if not (var_info['type'] == 'FLOAT' and expr_type == 'INT'):
                    self.errors.append({
                        "type": "TypeError",
                        "message": f"Cannot assign {expr_type} to {var_info['type']} variable",
                        "line": ctx.start.line,
                        "column": ctx.start.column
                    })
        
        var_info['initialized'] = True
        var_info['uses'] += 1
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
                self.addSymbol(param_name, param_type, 'parameter', param, initialized=True)
        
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
                        "type": "TypeError",
                        "message": f"Argument {i+1}: expected {exp}, got {act}",
                        "line": ctx.arguments().expression(i).start.line,
                        "column": ctx.arguments().expression(i).start.column
                    })
        

        func_symbol["uses"] += 1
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
        
        if self.functionType == 'VOID':
            if ctx.data() is not None:
                self.errors.append({
                    "type": "ReturnValueError",
                    "message": "Void function cannot return a value",
                    "line": ctx.start.line,
                    "column": ctx.start.column
                })
                
        else:
            if ctx.data() is None:
                self.errors.append({
                    "type": "MissingReturnValueError",
                    "message": "Non-void function must return a value",
                    "line": ctx.start.line,
                    "column": ctx.start.column
                })
            else:
                data_type = self.getExpressionType(ctx.data())
                if data_type != self.functionType:
                    self.errors.append({
                        "type": "TypeError",
                        "message": f"Return type {data_type} does not match function type {self.functionType}",
                        "line": ctx.start.line,
                        "column": ctx.start.column
                    })
        return self.visitChildren(ctx)
    
    # Visit a parse tree produced by W_ANTLRParser#control_stmt.
    def visitControl_stmt(self, ctx: W_ANTLRParser.Control_stmtContext):
        if ctx.getText() == 'break':
            # Get rule index directly from the parser attached to the context
            for_rule_index = ctx.parser.RULE_for_stmt
            while_rule_index = ctx.parser.RULE_while_stmt
            dowhile_rule_index = ctx.parser.RULE_dowhile_stmt
            
            current = ctx.parentCtx
            in_loop = False
            while current:
                if current.getRuleIndex() in (for_rule_index, while_rule_index, dowhile_rule_index):
                    in_loop = True
                    break
                current = current.parentCtx
            if not in_loop:
                self.errors.append({
                    "type": "SyntaxError",
                    "message": "'break' outside loop",
                    "line": ctx.start.line,
                    "column": ctx.start.column
                })
        return self.visitChildren(ctx)
    
    # Visit a parse tree produced by W_ANTLRParser#if_stmt. 
    def visitIf_stmt(self, ctx: W_ANTLRParser.If_stmtContext):
        # Check main condition
        cond_type = self.visitBoolean_expression(ctx.boolean_expression())

        if cond_type != "BOOLEAN":
            self.errors.append({
                "type": "TypeError",
                "message": f"If condition must be BOOLEAN got {cond_type}",
                "line": ctx.boolean_expression().start.line,
                "column": ctx.boolean_expression().start.column
            })

        # Visit 'then' block
        self.enterScope()
        self.visit(ctx.block())
        self.exitScope()
    
        elseif_rule_index = ctx.parser.RULE_elseif_stmt
        else_rule_index = ctx.parser.RULE_else_stmt
         
        # Check else/elseif
        for i in range(1, ctx.getChildCount()):
            child = ctx.getChild(i)
            if isinstance(child, ParserRuleContext):  
                if child.getRuleIndex() == elseif_rule_index:
                    self.visitElseif_stmt(child)
                elif child.getRuleIndex() == else_rule_index:
                    self.visitElse_stmt(child)
    
    # Visit a parse tree produced by W_ANTLRParser#elseif_stmt.
    def visitElseif_stmt(self, ctx: W_ANTLRParser.Elseif_stmtContext):
        # Check elseif condition
        elseif_cond = ctx.boolean_expression()
        cond_type = self.visit(elseif_cond)
        if cond_type != "BOOLEAN":
            self.errors.append({
                "type": "TypeError",
                "message": f"Elseif condition must be BOOLEAN got {cond_type}",
                "line": elseif_cond.start.line,
                "column": elseif_cond.start.column
            })

        # Visit elseif block
        self.enterScope()
        self.visit(ctx.block())
        self.exitScope()
        
    # Visit a parse tree produced by W_ANTLRParser#elseif_stmt.
    def visitElse_stmt(self, ctx: W_ANTLRParser.Else_stmtContext):
        # Visit else block
        self.enterScope()
        self.visit(ctx.block())
        self.exitScope()
    
    # Visit a parse tree produced by W_ANTLRParser#ternary_stmt.
    def visitTernary_stmt(self, ctx: W_ANTLRParser.Ternary_stmtContext):
        var_name = ctx.data(0).name().getText()
        var_info = self.findSymbol(var_name)
        
        # Verificar que la variable exista
        if not var_info:
            self.errors.append({
                "type": "UndeclaredError",
                "message": f"Variable '{var_name}' not declared",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
        
        # Verificar que la condición sea booleana
        condition_type = self.getExpressionType(ctx.boolean_expression())
        if condition_type != "BOOLEAN" and condition_type != "error":
            self.errors.append({
                "type": "TypeError",
                "message": f"Ternary condition must be BOOLEAN, got {condition_type}",
                "line": ctx.boolean_expression().start.line,
                "column": ctx.boolean_expression().start.column
            })
        
        # Verificar que los valores then y else sean del mismo tipo que la variable
        then_type = self.getExpressionType(ctx.data(1))
        else_type = self.getExpressionType(ctx.data(2))
        
        if then_type != var_info['type']:
            self.errors.append({
                "type": "TypeError",
                "message": f"Then value type ({then_type}) does not match variable type ({var_info['type']})",
                "line": ctx.data(0).start.line,
                "column": ctx.data(0).start.column
            })
        
        if else_type != var_info['type']:
            self.errors.append({
                "type": "TypeError",
                "message": f"Else value type ({else_type}) does not match variable type ({var_info['type']})",
                "line": ctx.data(1).start.line,
                "column": ctx.data(1).start.column
            })
        
        # Marcar la variable como inicializada
        var_info['initialized'] = True
        var_info['uses'] += 1
        return self.visitChildren(ctx)
    
    # Visit a parse tree produced by W_ANTLRParser#switch_stmt.
    def visitSwitch_stmt(self, ctx: W_ANTLRParser.Switch_stmtContext):
        var_name = ctx.name().getText()
        var_info = self.findSymbol(var_name)
        if not var_info:
            self.errors.append({
                "type": "UndeclaredError",
                "message": f"Variable '{var_name}' not declared",
                "line": ctx.name().start.line,
                "column": ctx.name().start.column
            })
            return
        
        var_type = var_info['type']
        if var_type !=  "INT":
            self.errors.append({
                "type": "TypeError",
                "message": f"Switch variable must be INT, got {var_type}",
                "line": ctx.name().start.line,
                "column": ctx.name().start.column
            })
            return
        
        var_info['uses'] += 1
        
        for case_ctx in ctx.case():
            self.enterScope()
            self.visit(case_ctx.block())
            self.exitScope()

        if ctx.block():
            self.enterScope()
            self.visit(ctx.block())
            self.exitScope()
        return None
    
    # Visit a parse tree produced by W_ANTLRParser#for_stmt.
    def visitFor_stmt(self, ctx: W_ANTLRParser.For_stmtContext):
        # Process loop variable (assumed to be a declaration)
        self.enterScope()
        self.visit(ctx.data())  # Should handle INT i = 0
        
        # Check condition
        cond_type = self.visit(ctx.boolean_expression())
        if cond_type != "BOOLEAN":
            self.errors.append({
                "type": "TypeError",
                "message": "For loop condition must be BOOLEAN",
                "line": ctx.boolean_expression().start.line,
                "column": ctx.boolean_expression().start.column
            })
        
        # Check step is INT
        step_ctx = ctx.int_()
        step_type = self.visit(step_ctx)
        if step_type != "INT":
            self.errors.append({
                "type": "TypeError",
                "message": "For loop step must be INT",
                "line": step_ctx.start.line,
                "column": step_ctx.start.column
            })
        
        # Visit loop body
        self.visit(ctx.block())
        self.exitScope()
        return None

    # Visit a parse tree produced by W_ANTLRParser#while_stmt.
    def visitWhile_stmt(self, ctx: W_ANTLRParser.While_stmtContext):
        cond_type = self.visit(ctx.boolean_expression())
        if cond_type != "BOOLEAN":
            self.errors.append({
                "type": "TypeError",
                "message": "While condition must be BOOLEAN",
                "line": ctx.boolean_expression().start.line,
                "column": ctx.boolean_expression().start.column
            })
        
        self.enterScope()
        self.visit(ctx.block())
        self.exitScope()
        return None

    # Visit a parse tree produced by W_ANTLRParser#dowhile_stmt.
    def visitDowhile_stmt(self, ctx: W_ANTLRParser.Dowhile_stmtContext):
        self.enterScope()
        self.visit(ctx.block())
        self.exitScope()
        
        cond_type = self.visit(ctx.boolean_expression())
        if cond_type != "BOOLEAN":
            self.errors.append({
                "type": "TypeError",
                "message": "Do-While condition must be BOOLEAN",
                "line": ctx.boolean_expression().start.line,
                "column": ctx.boolean_expression().start.column
            })
        return None
        
    # Visit a parse tree produced by W_ANTLRParser#brackets_access.
    def visitBrackets_access(self, ctx: W_ANTLRParser.Brackets_accessContext):
        array_name = ctx.name().getText()
        index_type = self.getExpressionType(ctx.data())
        array_info = self.findSymbol(array_name)
        
        if not array_info:
            self.errors.append({
                "type": "TypeError",
                "message": f"'{array_name}' is not an array",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
        elif array_info['category'] not in ['array', 'dict']:
            self.errors.append({
                "type": "TypeError",
                "message": f"'{array_name}' is not an array nor a dict",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
        elif index_type != 'INT' and array_info['category'] == 'array':
            self.errors.append({
                "type": "TypeError",
                "message": f"Array index must be INT, got {index_type}",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
        elif index_type not in ['INT', 'STRING']  and array_info['category'] == 'dict':
            self.errors.append({
                "type": "TypeError",
                "message": f"Dictionary key must be INT or STRING, got {index_type}",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
        return self.visitChildren(ctx)
    
    # Visit a parse tree produced by W_ANTLRParser#structure_access.
    def visitStructure_access(self, ctx: W_ANTLRParser.Structure_accessContext):
        struct_name = ctx.name(0).getText()
        member_name = ctx.name(1).getText()
        struct_info = self.findSymbol(struct_name)
        
        if not struct_info or struct_info['category'] != 'struct':
            self.errors.append({
                "type": "TypeError",
                "message": f"'{struct_name}' is not a structure",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
        elif member_name not in struct_info.get('extras', {}).get('names', []):
            self.errors.append({
                "type": "NameError",
                "message": f"Structure '{struct_name}' has no member '{member_name}'",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
        return self.visitChildren(ctx)

    # Visit a parse tree produced by W_ANTLRParser#class_def.
    def visitClass_def(self, ctx: W_ANTLRParser.Class_defContext):
        class_name = ctx.name(0).getText()
        parent_name = ctx.name(1).getText() if ctx.name(1) else None
        
        # Add class to symbol table
        self.addSymbol(class_name, "CLASS", "class", ctx, extras={"parent": parent_name})
        
        self.enterScope(name=f"class_{class_name}")
        if parent_name:
            parent_scope = f"class_{parent_name}"
            if parent_scope not in self.symbolTable:
                self.errors.append({
                    "type": "UndeclaredError",
                    "message": f"Parent class '{parent_name}' not found",
                    "line": ctx.name(1).start.line,
                    "column": ctx.name(1).start.column
                })
            else:
                self.symbolTable[self.currentScope]["parent"] = parent_scope
        
        # Process attributes and methods with access levels
        access_levels = ctx.level_access()
        attr_access = self.visit(access_levels[0]) if len(access_levels) > 0 else "public"
        method_access = self.visit(access_levels[1]) if len(access_levels) > 1 else "public"
        
        for decl in ctx.attr().declaration():
            decl_type = self.visit(decl.data_type())
            decl_name = decl.name().getText()
            self.addSymbol(decl_name, decl_type, "attribute", decl, extras={"access": attr_access})
        
        for method in ctx.methods().function_stmt():
            self.visit(method)  # Methods will inherit class scope
        self.exitScope()
        return None
    
    # Visit a parse tree produced by W_ANTLRParser#object_def.
    def visitObject_def(self, ctx: W_ANTLRParser.Object_defContext):
        class_name = ctx.name(0).getText()
        obj_name = ctx.name(1).getText()
        
        if not self.findSymbol(class_name):
            self.errors.append({
                "type": "UndeclaredError",
                "message": f"Class '{class_name}' not found",
                "line": ctx.name(0).start.line,
                "column": ctx.name(0).start.column
            })
        else:
            self.addSymbol(obj_name, class_name, "object", ctx)
        return self.visitChildren(ctx)
    
    # Visit a parse tree produced by W_ANTLRParser#trycatch_stmt.
    def visitTrycatch_stmt(self, ctx: W_ANTLRParser.Trycatch_stmtContext):
        self.enterScope()
        self.visit(ctx.block(0))  # Try block
        self.exitScope()
        
        if ctx.catch():
            self.enterScope()
            if ctx.catch().name():
                exc_var = ctx.catch().name().getText()
                self.addSymbol(exc_var, "STRING", "variable", ctx.catch(), initialized=True)
            self.visit(ctx.block(1))  # Catch block
            self.exitScope()
        
        if ctx.else_block():
            self.enterScope()
            self.visit(ctx.block(2))  # Else block
            self.exitScope()
        return None

    # Visit a parse tree produced by W_ANTLRParser#raise_stmt.
    def visitRaise_stmt(self, ctx: W_ANTLRParser.Raise_stmtContext):
        msg_ctx = ctx.str_()
        if not msg_ctx:
            self.errors.append({
                "type": "TypeError",
                "message": "Raise statement requires a string message",
                "line": ctx.start.line,
                "column": ctx.start.column
            })
        return self.visitChildren(ctx)
    
    # Visit a parse tree produced by W_ANTLRParser#in_stmt.
    def visitIn_stmt(self, ctx: W_ANTLRParser.In_stmtContext):
        data_ctx = ctx.data()
        if not data_ctx.name():
            self.errors.append({
                "type": "SyntaxError",
                "message": "Input must be assigned to a variable",
                "line": data_ctx.start.line,
                "column": data_ctx.start.column
            })
        else:
            var_name = data_ctx.name().getText()
            var_info = self.findSymbol(var_name)
            if var_info and not var_info['initialized']:
                var_info['initialized'] = True
        return self.visitChildren(ctx)

    # Visit a parse tree produced by W_ANTLRParser#out_stmt.
    def visitOut_stmt(self, ctx: W_ANTLRParser.Out_stmtContext):
        expr_type = self.getExpressionType(ctx.data())
        if expr_type == "error":
            self.errors.append({
                "type": "TypeError",
                "message": "Invalid expression in output statement",
                "line": ctx.data().start.line,
                "column": ctx.data().start.column
            })
        return self.visitChildren(ctx)
    
    # Visit a parse tree produced by W_ANTLRParser#import_stmt.
    def visitImport_stmt(self, ctx: W_ANTLRParser.Import_stmtContext):
        module_name = ctx.name(0).getText()
        alias = ctx.name(2).getText() if ctx.name(2) else module_name
        self.addSymbol(alias, "MODULE", "import", ctx)
        return self.visitChildren(ctx)
    
    # Visit a parse tree produced by W_ANTLRParser#data.
    def visitData(self, ctx:W_ANTLRParser.DataContext):
        if ctx.name():
            var_name = ctx.name().getText()
            symbol = self.findSymbol(var_name)
            if symbol:
                if not symbol['initialized']:
                    self.errors.append({
                        "type": "UninitializedError",
                        "message": f"Variable '{var_name}' used before initialization",
                        "line": ctx.start.line,
                        "column": ctx.start.column
                    })
                symbol['uses'] += 1
            else:
                self.errors.append({
                    "type": "UndeclaredError",
                    "message": f"Variable '{var_name}' not declared",
                    "line": ctx.start.line,
                    "column": ctx.start.column
                })
            return symbol['type'] if symbol else "unknown"
        
        if ctx.float_():
            return "FLOAT"
        elif ctx.int_():
            return "INT"   
        elif ctx.boolean():
            return "BOOLEAN"
        elif ctx.str_():
            return "STRING"
        elif ctx.call_function():
            func_name = ctx.call_function().name().getText()
            symbol = self.findSymbol(func_name)
            return symbol["type"] if symbol else "undeclared"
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

    # Visit a parse tree produced by W_ANTLRParser#data_type.
    def visitData_type(self, ctx:W_ANTLRParser.Data_typeContext):
        return ctx.getText().upper()
    
    # Visit a parse tree produced by W_ANTLRParser#name.
    def visitName(self, ctx:W_ANTLRParser.NameContext):
        return ctx.getText()
    
    # Keep default behavior for unmodified nodes
    def visitChildren(self, node):
        return super().visitChildren(node)

del W_ANTLRParser