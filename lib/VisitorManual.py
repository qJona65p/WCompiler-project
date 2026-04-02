def leer_nodos(arbol):
    print(arbol)
    pilaNivel = []
    pila_dcl = []
    scopeCount = 0
    palabra = ""
    popCount = 0
    for i in range(len(arbol)):
        if arbol[i] == "(":
            if len(palabra) > 0:
                pilaNivel.append([scopeCount, palabra])
            palabra = ""
            print(pilaNivel)
            popCount -= 1
        elif arbol[i] == ")":
            if len(palabra) > 0:
                pilaNivel.append([scopeCount, palabra])
            palabra = ""
            compuesto(pila_dcl, pilaNivel.pop(), pilaNivel[-1])
            popCount += 1
            if popCount > 1:
                analisis(pila_dcl)
        elif arbol[i] == "{":
            scopeCount += 1
        elif arbol[i] == "}":
            scopeCount -= 1
        elif arbol[i] == " " and arbol[i+1] not in ["(", ")", "{", "}", ":", ","]:
             palabra = palabra + arbol[i]
        elif arbol[i] not in [" ", ":", ","]:
            palabra = palabra + arbol[i]
            
def compuesto(pila, dato, operacion):
    """
    operation : data arithmetic_operators data;
    expression : name assignment_operators operation;
    boolean_expression : data boolean_operators data;
    assignment : name assignment_operators data;
    declaration : data_type ( name | assignment | expression )
    array_def : data_type name  '[' data (',' data)* ']';
    dictionary_def : name ':' '{' ( '[' name ',' data ']' ( ',' '[' name ',' data ']' )* )? '}';
    structure_def : 'structure' name ':' '[' declaration ( ',' declaration )* ']';

    function_stmt : ( data_type ) name '(' parameters ')' ':' block;
    call_function : name '(' arguments ')';
    parameters : (parameter ( ',' parameter)* )?;
    parameter : data_type name;
    arguments : ( data ( ',' data )* )?;
    return_stmt : 'return' data;
    class_def : 'class' name ( 'friend of' name )? ( 'extends' name )? ':' '{'  level_access ':'  attr  level_access ':'  methods '}';

    object_def : name name ( 'EQUAL' methods )?;
    """

def analisis(pila):
    errors = {}
    print(pila)
    
    return errors     
        
tree = '(start (statement (simple_statement (declaration (data_type BOOLEAN) (assignment (name bool) (assignment_operators EQUAL) (data (boolean TRUE)))))) (statement (compl_statement (function_stmt (data_type INT) (name five) ( parameters ) : (block { (simple_statement (control_stmt (return_stmt return (data (int (num 5)))))) })))) (statement (compl_statement (function_stmt (data_type void) (name funcion) ( (parameters (parameter (data_type INT) (name b)) , (parameter (data_type STRING) (name str))) ) : (block { (simple_statement (declaration (data_type INT) (name c))) (simple_statement (conditional_stmt (if_stmt if (boolean_expression (data (name bool)) (boolean_operators AND) (data (boolean TRUE))) then : (block { (simple_statement (declaration (data_type INT) (assignment (name a) (assignment_operators EQUAL) (data (int (num 2)))))) (simple_statement (expression (name c) (assignment_operators EQUAL) (operation (data (name a)) (arithmetic_operators ADD) (data (name b))))) (simple_statement (conditional_stmt (if_stmt if (boolean_expression (data (name c)) (boolean_operators OR) (data (name b))) then : (block { (simple_statement (declaration (data_type BOOLEAN) (assignment (name y) (assignment_operators EQUAL) (data (boolean TRUE))))) })))) }) else then : (block { (simple_statement (declaration (data_type STRING) (name str3))) })))) })))) (statement (simple_statement (declaration (data_type INT) (assignment (name z) (assignment_operators EQUAL) (data (int (num -5.2))))))) (statement (simple_statement (declaration (data_type STRING) (assignment (name str) (assignment_operators EQUAL) (data (str "juas")))))) (statement (simple_statement (declaration (data_type STRING) (assignment (name str2) (assignment_operators EQUAL) (data (str "Hello \"World\"")))))) (statement (simple_statement (call_function (name five) ( arguments )))) (statement (simple_statement (call_function (name funcion) ( (arguments (data (int (num 5))) , (data (name str))) )))))'
leer_nodos(tree)