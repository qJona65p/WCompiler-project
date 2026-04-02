from lark import Lark
from lark.indenter import Indenter
from lark.exceptions import UnexpectedInput
import re

def getLarkParser(grammarPath):
    class TreeIndenter(Indenter):
        NL_type = 'NEWLINE'
        OPEN_PAREN_types = []
        CLOSE_PAREN_types = []
        INDENT_type = 'INDENT'
        DEDENT_type = 'DEDENT'
        tab_len = 4

    with open(grammarPath, "r") as file:
        grammar = file.read()

    try:
        parser = Lark(grammar, parser="lalr", postlex=TreeIndenter())
        return True, parser
        
    except Exception as error:
        return False, error

def verifySyntax(parser, filePath):
    with open(filePath, "r") as file:
        codigo = file.read()
        pass
    try:
        parser.parse(codigo)
        tokens = list(parser.lex(codigo))
        return True, tokens

    except UnexpectedInput as error:
        return False, error

def getKeywords(grammarPath: str):
    # Obtener directorio y nombres de archivo de Gramatica y Keywords
    for pos in reversed(range(0, len(grammarPath))):
        if grammarPath[pos] == "/":
            filePath = grammarPath[0:pos+1]
            grammarFileName = grammarPath[pos+1:]
            break
    keywordsFileName = grammarFileName.split(".")[0]+"Keywords.txt"
    
    try:
        # Si el archivo *Keywords.txt existe leer Keywords
        with open(filePath+keywordsFileName, "r") as file:
            print("obteniendo keywords de " + filePath+keywordsFileName)
            content = file.read()
            keywordsList = content.split(",")
            return keywordsList
    except:
        print("buscando keywords de " + grammarPath)
        # Si el archivo no existe obtener Keywords de la gramatica
        with open(grammarPath, "r") as file:
            content = file.read()
            kw = []
            abrir=0
            for m in re.finditer('\"', content):
                if abrir==0:
                    if content[m.end()].isalpha():
                        start=m.end()
                        abrir=1
                elif abrir==1 and len(content[start:m.start()]) > 1:
                    kw.append(content[start:m.start()])
                    abrir=0
            keywordList = list(set(kw))
        
        keywordsListStr = ""
        for keyword in keywordList:
            keywordsListStr+=keyword+","
        keywordsListStr = keywordsListStr[:-1]
            
        # Guardar las keywords en el archivo *Keywords.txt
        with open(filePath+keywordsFileName, "w") as file:
            file.write(keywordsListStr)
            
        return keywordList

def tokensToSymbols(tokenList):
    # symbols -> "Nombre", "Categoria", "Tipo", "Valor", Alcance, "Declaracion", "# de Referencias", Estado
    # ubicacion en memoria | Informacion de estructura
    # ["Nombre", "Categoria", "Tipo", "Valor", "Alcance", "Declaracion", "Referencias", "Estado"]
    symbols = []
    symbolID = 0
    numID = 0
    for token in tokenList:
        if token.type in ["CNAME", "SIGNED_NUMBER", ]:
            if token.value not in [symbol[2] for symbol in symbols]:
                # Agregar nuevo simbolo si el token no esta insertado
                if token.type == "CNAME":
                    symbols.append([symbolID, token.type, "", f"{token.value}", "", f"{token.line}"])
                elif token.type == "SIGNED_NUMBER":
                    exist = False
                    for sym in symbols:
                        if sym[1] == "SIGNED_NUMBER" and sym[3] == f"{token.value}":
                            sym[4] = sym[4]+f",{token.line}"
                            exist = True
                            break
                    if not exist:
                        symbols.append([symbolID, token.type, "", "num"+str(numID), token.value, f"{token.line}"])
                    numID += 1
                symbolID += 1
            else:
                # Agregar referencia cuando el simbolo existe
                for symbol in symbols:
                    if symbol[1] == "CNAME" and symbol[2] == f"{token.value}":
                        symbol[4] = symbol[4]+f",{token.line}"
                        
            #print(f"Tipo: {token.type} Token: {token.value} Posicion: {token.line}.{token.column}"+"\n")
    symbols.insert(0, ["ID", "Categoria", "Tipo", "Nombre", "Valor", "Referencias"])
    return symbols