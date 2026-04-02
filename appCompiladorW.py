import tkinter as tk
from tkinter import ttk, filedialog
from tkinter import font as tkFont
from functools import partial
import re
import subprocess
import json

from lib import analizadorLex

grammarName = "W"
grammarFileExt = ".wcode"
grammarPath = "lib/WGrammar.ebnf"
ANTLRLexerPath = "lib/grammarSyntax/ANTLRLexer.py" 

# Crear ventana
ventana = tk.Tk()
ventana.title("Compilador W")
ventana.geometry("1000x600")
ventana.minsize(600, 300)
ventana.iconphoto(True, tk.PhotoImage(file="lib/icons/Pixel2B.png"))

# Estilos
fondoSup = "#3c3c3c"
fondoLateral = "#252526"
fondoCodigo = "#1e1e1e"
fondoButton = "#37373d"
fondoButtonClick = "#595963"
letrasBlancas = "#eeeeda"
numerosLinea = "#858585"

buttonFont = tkFont.Font(family="Comic Sans MS", size=15, weight="normal")
buttonFontSmall = tkFont.Font(family="Comic Sans MS", size=11, weight="normal")
codeFont = tkFont.Font(family="Cascadia Code", size=11, weight="normal")
terminalFont = tkFont.Font(family="Cascadia Code", size=10, weight="normal")
tabFont = tkFont.Font(family="Comic Sans MS", size=10, weight="normal")
tabFontUd = tkFont.Font(family="Comic Sans MS", underline=True, size=10, weight="normal")

style = ttk.Style()
style.theme_use("clam")

style.layout("TNotebook", [])
style.configure("TNotebook", borderwidth=0, focuscolor=fondoCodigo, background=fondoCodigo)
style.configure("TNotebook.Tab", 
                borderwidth=0, anchor="center", font=tabFont, 
                background=fondoCodigo, foreground=numerosLinea,
                lightcolor='', darkcolor='', bordercolor='', focuscolor='')
style.map("TNotebook.Tab",
          padding=[("selected", (30, 4)), ("!selected", (30, 4))],
          background=[("selected", fondoCodigo), ("!selected", fondoCodigo)], 
          foreground=[("selected", letrasBlancas)],
          font=[("selected", tabFontUd), ("!selected", tabFont)])

style.configure("Sash", sashthickness=4)

# Iconos
helpIcon = tk.PhotoImage(width=16, height=16, file="lib/icons/helpIcon.png")
runIcon = tk.PhotoImage(width=16, height=16, file="lib/icons/runIcon.png")
newIcon = tk.PhotoImage(width=36, height=36, file="lib/icons/plusIcon.png")
openIcon = tk.PhotoImage(width=36, height=36, file="lib/icons/folderIcon.png")
saveIcon = tk.PhotoImage(width=36, height=36, file="lib/icons/diskIcon.png")

# Clase de control de eventos
class EventMemory():
    class Event():
        def __init__(self, pos, text, action="type"):
            self.cursorPos = pos
            self.text = text
            self.action = action
    
    def __init__(self, root, frame, textContainer):
        self.index = 0
        self.maxEvents = 100
        self.pastEvents = []
        self.lastKey = None
        self.selectionBuffer = ""
        self.root = root
        self.frame = frame
        self.textContainer = textContainer
        
        self.root.bind("<Control-z>", lambda e: self.undoEvent())
        self.root.bind("<Control-Z>", lambda e: self.undoEvent())
        self.root.bind("<Control-y>", lambda e: self.redoEvent())
        self.root.bind("<Control-Y>", lambda e: self.redoEvent())

        self.root.bind("<KeyPress>", self.addEvent)
        self.textContainer.bind("<<Selection>>", lambda e: self.getSelection())
    
    def getSelection(self):
        try:
            self.selectionBuffer = self.textContainer.selection_get()
        except:
            self.selectionBuffer = ""
        
    def addEvent(self, event):
        if event.keysym in ["Control_L", "Shift_L", "Alt_L", "Caps_Lock", "Left", "Right", "Up", "Down"]:
            return
        
        cursorPos = self.textContainer.index("insert")
        action = "type"
        text = event.char
        
        if event.keysym == "BackSpace" or event.keysym == "space":
            action = "untype"
            text = self.selectionBuffer if self.selectionBuffer else self.textContainer.get(cursorPos + "-1c", cursorPos)
            
        if event.keysym == "v" and event.state & 0x4:
            text = self.root.clipboard_get()
            action = "type"
        
        if self.lastKey != event.keysym or action == "untype":
            self.pastEvents = self.pastEvents[:self.index]
            self.pastEvents.append(self.Event(cursorPos, text, action))
            self.index += 1
            
            if len(self.pastEvents) > self.maxEvents:
                self.pastEvents.pop(0)
                self.index -= 1
        else:
            self.pastEvents[-1].text += text
        self.lastKey = event.keysym
        self.selectionBuffer = ""
            
    def undoEvent(self):
        if self.index > 0:
            self.index -= 1
            event = self.pastEvents[self.index]
            self.textContainer.mark_set("insert", event.cursorPos)
            
            if event.action == "type":
                print("unduin typing: ", event.text)
                self.textContainer.delete(f"{event.cursorPos}-{len(event.text)}c", event.cursorPos)
            elif event.action == "untype":
                print("unduin deleting: ", event.text)
                self.textContainer.insert(event.cursorPos, event.text)
                #Highlight if more than one line
            self.textContainer.see("insert")
            self.frame.highlightFile()
        else:
            print("notin to unduin")
              
    def redoEvent(self):
        if self.index < len(self.pastEvents):
            event = self.pastEvents[self.index]
            self.textContainer.mark_set("insert", event.cursorPos)
            
            if event.action == "type":
                print("reduin typing: ", event.text)
                self.textContainer.insert(event.cursorPos, event.text)
            elif event.action == "untype":
                print("reduin deleting: ", event.text)
                self.textContainer.delete(f"{event.cursorPos}-{len(event.text)}c", event.cursorPos)
                
            self.index += 1
            self.textContainer.see("insert")
        else:
            print("notin to reduin")
            
# Frame Superior
class FrameSuperior():
    def __init__(self, root):
        # Valores de nombre y directorio del archivo
        self.root = root
        self.workFileName = "Untitled"
        self.workFilePath = ""
        self.keywordList = analizadorLex.getKeywords(grammarPath)
        
        self.supFrame = tk.Frame(self.root, bg=fondoSup, height=25)
        
        self.workFileNameLabel = tk.Label(self.supFrame, bg=self.supFrame.cget("bg"), foreground=letrasBlancas, 
                                          font=tabFont, text="Editando: "+self.workFileName)
        self.workFileStatus = tk.Label(self.supFrame, bg=self.supFrame.cget("bg"), foreground=fondoCodigo, 
                                       font=tabFont, text="(No guardado)")
        self.workFileNameLabel.pack(side="left", padx=5)
        self.workFileStatus.pack(side="left")
        
        self.runButton = self.makeButtonFrameSuperior("F5", runIcon, partial(runFile))
        self.helpButton = self.makeButtonFrameSuperior("F1", helpIcon, partial(helpDialog))
        self.runButton.pack(side="right")
        self.helpButton.pack(side="right")
        
        self.supFrame.pack(side="top", fill="x")
    
    def makeButtonFrameSuperior(self, textHint, icon, function):
        return tk.Button(self.supFrame, text=textHint, font=tabFont, foreground=letrasBlancas, image=icon, width=35, height=25, 
                            bg=fondoButton, activebackground=fondoButtonClick, compound="right", anchor="e", padx=5,
                            highlightthickness = 0, bd = 0, command=function)
    
    def updateFileName(self, filePath):
        if filePath != "":
            self.workFilePath = filePath
            for pos in reversed(range(0, len(filePath))):
                if filePath[pos] == "/":
                    self.workFileName = filePath[pos+1:]
                    break
            self.workFileNameLabel.configure(text="Editando: "+self.workFileName)
        else:
            self.workFileName = "Untitled"
            self.workFilePath = ""
            self.workFileNameLabel.configure(text="Editando: "+self.workFileName)

# Frame izquierdo (Botones)
class FrameButtons():
    def __init__(self, root):
        self.root = root
        self.frameButtons = tk.Frame(self.root, bg=fondoLateral, pady=5)

        self.newButton = self.makeButtonPanelDerecho(self.frameButtons, "Nuevo", newIcon, partial(newFile))
        self.openButton = self.makeButtonPanelDerecho(self.frameButtons, "Abrir", openIcon, partial(openFile))
        self.saveButton = self.makeButtonPanelDerecho(self.frameButtons, "Guardar", saveIcon, partial(saveFile))
        
        self.newButton.pack(pady=6, padx=10, fill="x", side="top")
        self.openButton.pack(pady=6, padx=10, fill="x", side="top")
        self.saveButton.pack(pady=6, padx=10, fill="x", side="top")

        self.frameButtons.pack(side="left", fill="y")
    
    def makeButtonPanelDerecho(self, parent, texto, icono, func=None, width=125, height=36):
        return tk.Button(parent, text=texto, image=icono, font=buttonFont, bg=fondoButton, fg=letrasBlancas, 
                        activebackground=fondoButtonClick, activeforeground=letrasBlancas, command = func,
                        compound="left", anchor="w", padx=10, width=width, height=height, wraplength=width-20)

# Frame derecho principal (contiene codigo y terminal)
class FrameMainCode():
    def __init__(self, root):
        self.root = root
        self.scrollPos = 0
        self.mainFrame = tk.Frame(self.root, bg="white", width=400, height=400)
        self.mainFrame.pack(side="right", fill="both", expand=True)

        # PanedWindow para hacer el ajuste en altura
        self.panedWindow = ttk.PanedWindow(self.mainFrame, orient="vertical", height=0)
        self.panedWindow.pack(fill="both", expand=True)
        
        # Frame superior derecho (Codigo)
        self.makeFrameCodigo()

        # Frame inferior derecho (Terminal y Salida)
        self.makeFrameTerminal()
        
        self.root.bind("<Control-a>", lambda e: self.editCode.tag_add("sel", "1.0", "end"))
        self.root.bind("<Control-A>", lambda e: self.editCode.tag_add("sel", "1.0", "end"))
        self.root.bind("<Control-v>", lambda e: self.highlightFile())
        self.root.bind("<Control-V>", lambda e: self.highlightFile())
    
    def makeFrameCodigo(self):
        # Codigo editable
        self.editCode = tk.Text(self.panedWindow, font=codeFont, spacing1=1, tabs=codeFont.measure('    '), borderwidth=0, padx=5,
                                bg=fondoCodigo, foreground=letrasBlancas, insertbackground=letrasBlancas)
        self.editCode.pack(side="right", expand=True, fill="both")
        
        self.panedWindow.add(self.editCode, weight=1)
        
        # Configuracion de color para los tags
        self.editCode.tag_configure("error", background="firebrick4")
        self.editCode.tag_configure("error2", background="red2")
        self.editCode.tag_configure("keyword", foreground="DodgerBlue2")
        self.editCode.tag_configure("number", foreground="medium aquamarine") # DarkOliveGreen4
        self.editCode.tag_configure("comment", foreground="sea green")
        self.editCode.tag_configure("string", foreground="salmon1")
        self.editCode.tag_configure("bracket", foreground="gold")
        
        self.editCode.bind("<KeyRelease>", self.highlightLine)
    
    def makeFrameTerminal(self):
        frameTerminal = tk.Frame(self.panedWindow, bg=fondoCodigo, height=0)
        self.panedWindow.add(frameTerminal, weight=0)
        self.tabControl = ttk.Notebook(frameTerminal, height=120)

        # Tab Terminal / Errores
        self.tabTerminal = tk.Text(self.tabControl, font=terminalFont, padx=5, state="disabled", height=0,
                                bg=fondoCodigo, foreground=letrasBlancas, insertbackground=letrasBlancas)
        
        # Tab Tokens
        self.tabTokens = tk.Text(self.tabControl, font=terminalFont, padx=5, state="disabled", height=0,
                                bg=fondoCodigo, foreground=letrasBlancas, insertbackground=letrasBlancas)
        
        # Tab Tabla de simbolos
        self.tabSimbolos = tk.Text(self.tabControl, font=terminalFont, padx=5, state="disabled", height=0,
                                bg=fondoCodigo, foreground=letrasBlancas, insertbackground=letrasBlancas)
        
        # Tab Salida
        self.tabOutput = tk.Text(self.tabControl, font=terminalFont, padx=5, state="disabled", height=0,
                                bg=fondoCodigo, foreground=letrasBlancas, insertbackground=letrasBlancas)
    
        self.tabControl.add(self.tabTerminal, text="Salida")
        self.tabControl.add(self.tabTokens, text="Tokens")
        self.tabControl.add(self.tabSimbolos, text="Tabla de simbolos")
        self.tabControl.pack(fill="both", expand=True)

    def highlightError(self, line, column):
        self.editCode.tag_add("error2", f"{line}.{column-1}", f"{line}.{column}")
        self.editCode.tag_add("error", f"{line}.0", f"{line}.end")
    
    def highlightFile(self):
        numLines = int(self.editCode.index('end-1c').split('.')[0])+1
        for i in range(0, numLines):
            self.highlightLine(line=i)
    
    def highlightLine(self, event=None, line=None):
        self.autoBrackets()
        frameSuperior.workFileStatus.configure(foreground=fondoCodigo)
        
        currentLine = line
        if currentLine == None:
            # Obtener posicion del cursor de texto
            currentLine = self.editCode.index("insert").split(".")[0]
        start = f"{currentLine}.0"
        end = f"{currentLine}.end"
        textLine = self.editCode.get(start, end)

        for tag in ["error2", "error", "keyword", "number", "comment", "string", "normal"]:
            self.editCode.tag_remove(tag, start, end)
        
        # Regex de los tags
        keywords = rf"\b({'|'.join(re.escape(kw) for kw in frameSuperior.keywordList)})\b"
        numbers = r'(?<!\w)-?\d+(\.\d+)?(?!\w)'
        comments = r"#.*"
        strings = r'(["\'])(?:\\\1|.)*?\1'

        patterns = [
            (comments, "comment"),
            (strings, "string"),
            (keywords, "keyword"),
            (numbers, "number")
        ]
        
        usedIx = set()
        for pattern, tag in patterns:
            for match in re.finditer(pattern, textLine):
                startPos = f"{currentLine}.{match.start()}"
                endPos = f"{currentLine}.{match.end()}"
                
                if (startPos, endPos) not in usedIx:
                    self.editCode.tag_add(tag, startPos, endPos)
                    usedIx.add((startPos, endPos))
    
    def autoBrackets(self):
        if eventMemory.lastKey not in ["Return", "Delete", "BackSpace", "Left", "Right", "Up", "Down", "space"]:
            pairs = {"(": ")", "{": "}", "[": "]", "'": "'", '"': '"'}
            
            index = self.editCode.index("insert").split(".")
            start = index[0]+"."+str(int(index[1])-1)
            end = index[0]+"."+str(int(index[1]))
            next = index[0]+"."+str(int(index[1])+1)
            
            lastChar = self.editCode.get(start, end)
            nextChar = self.editCode.get(end, next)
            
            if lastChar in pairs.keys() and nextChar != pairs[lastChar]:
                self.editCode.insert(end, pairs[lastChar])
                self.editCode.mark_set("insert", end)
            
    def addEntryTerminal(self, newEntry):
        self.tabTerminal.configure(state="normal")
        self.tabTerminal.insert("end", newEntry)
        self.tabTerminal.configure(state="disabled")
        self.tabTerminal.see("end-2c")
    
    def addEntryTokens(self, newEntry):
        self.tabTokens.configure(state="normal")
        self.tabTokens.insert("end", newEntry)
        self.tabTokens.configure(state="disabled")
        self.tabTokens.see("end-2c")
    
    def addEntrySimbolos(self, symbols=[]):
        colwidth1 = max(len(str(symbol[0])) for symbol in symbols)
        colwidth2 = max(len(str(symbol[1])) for symbol in symbols)
        colwidth3 = max(len(str(symbol[2])) for symbol in symbols)
        colwidth4 = max(len(str(symbol[3])) for symbol in symbols)
        colwidth5 = max(len(str(symbol[4])) for symbol in symbols)
        colwidth6 = max(len(str(symbol[5])) for symbol in symbols)
        
        self.tabSimbolos.configure(state="normal")
        for symbol in symbols:
            self.tabSimbolos.insert("end", f" | {symbol[0]:<{colwidth1}} | {symbol[1]:<{colwidth2}} | {symbol[2]:<{colwidth3}} | {symbol[3]:<{colwidth4}} | {symbol[4]:<{colwidth5}} | {symbol[5]:<{colwidth6}} |"+"\n")
    
        self.tabSimbolos.configure(state="disabled")
        self.tabSimbolos.see("end-2c")
    
    def tabErase(self):
        self.tabTokens.configure(state="normal")
        self.tabTokens.delete("1.0", "end")
        self.tabTokens.configure(state="disabled")
        self.tabSimbolos.configure(state="normal")
        self.tabSimbolos.delete("1.0", "end")
        self.tabSimbolos.configure(state="disabled")

def helpDialog(event=None):
    print("helpin")
    shortcuts = (
        ("<F1>", "Dialogo de ayuda"),
        ("<F2>", "Nuevo archivo"),
        ("<F3>", "Abrir archivo"),
        ("<F4>", "Guardar"),
        ("<F5>", "Comprobar erores"),
        ("<Ctrl-A>", "Seleccionar todo"),
        ("<Ctrl-S>", "Guardar"),
        ("<Ctrl-Y>", "Rehacer"),
        ("<Ctrl-Z>", "Deshacer")
    )
    frameMainCode.addEntryTerminal("Atajos implementados:\n")
    for shortcut in shortcuts:
        frameMainCode.addEntryTerminal(f"{shortcut[0]:<{10}} {shortcut[1]}"+"\n")
    frameMainCode.addEntryTerminal("\n")

def newFile(event=None):
    print("nuvo")
    frameSuperior.updateFileName("")
    frameMainCode.editCode.delete("1.0", "end")  

def openFile(event=None):
    print("abrindo")
    frameMainCode.editCode.delete("1.0", "end")
    
    filePath = filedialog.askopenfilename(
        title="Selecciona un archivo para abrir", 
        filetypes=[(grammarName, "*"+grammarFileExt), ("All Files", "*.*")])
    if filePath:
        print("Selected file:", filePath)
        with open(filePath, "r") as file:
            frameMainCode.editCode.insert("end", file.read())
        frameSuperior.updateFileName(filePath)
        frameMainCode.addEntryTerminal("> Opened file: " + frameSuperior.workFilePath + "\n\n")
        frameSuperior.workFileStatus.configure(foreground=fondoSup)
        
        frameMainCode.highlightFile()

def saveFile(event=None):
    print("gurdando")
    if frameSuperior.workFilePath != "":
        text = frameMainCode.editCode.get("1.0", "end-1c")
        with open(frameSuperior.workFilePath, "w") as file:
            file.write(text)
        frameMainCode.addEntryTerminal("> File saved at: " + frameSuperior.workFilePath + "\n\n")
        frameSuperior.workFileStatus.configure(foreground=fondoSup)
        return True
    else:
        filePathSave = filedialog.asksaveasfilename(
            title="Guardar archivo",
            initialfile=frameSuperior.workFileName,
            filetypes=[(grammarName+" File", "*"+grammarFileExt)],
            defaultextension="*"+grammarFileExt
        )
        if filePathSave:
            text = frameMainCode.editCode.get("1.0", "end-1c")
            with open(filePathSave, "w") as file:
                file.write(text)
            frameSuperior.updateFileName(filePathSave)
            frameMainCode.addEntryTerminal("> File saved at: " + frameSuperior.workFilePath + "\n\n")
            frameSuperior.workFileStatus.configure(foreground=fondoSup)
            return True
    frameMainCode.addEntryTerminal("> Failed to save file\n\n")
    return False

def runFile(event=None):
    print("runin")
    saved = saveFile()
    
    frameMainCode.addEntryTerminal("> Run file " + frameSuperior.workFilePath +":\n")
    frameMainCode.tabErase()
    frameMainCode.highlightFile()
    if saved:
        parserState, parser = analizadorLex.getLarkParser(grammarPath)
        if parserState:
            syntaxState, tokens = analizadorLex.verifySyntax(parser, frameSuperior.workFilePath)
            if syntaxState:
                print("Parseo correcto, gramatica valida")
                for token in tokens:
                    frameMainCode.addEntryTokens(f"Token: {token.value:<{25}} Categoria: {token.type:<{20}} Posicion: {token.end_line}"+"\n")
                #symbolTable = analizadorLex.SymbolTable(tokens)
                
                
                frameMainCode.addEntrySimbolos(analizadorLex.tokensToSymbols(tokens))
                
                # ANTLR Arbol
                outTree = subprocess.run(["python", ANTLRLexerPath, frameSuperior.workFilePath],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                
                print("Return code from ANTLR:", outTree.returncode)
                print(outTree.stderr)
                
                with open("tmp/errorLog.tmp", "r") as file:
                    errors = json.load(file)
                
                warnsStr = outTree.stdout[2: -3]
                warnings = warnsStr.split('", "')
                
                if len(errors) > 0:
                    frameMainCode.addEntryTerminal(f"Terminated with {len(errors)} error(s) and {len(warnings)} warnings: Total "+"\n")
                    for error in errors:
                        frameMainCode.addEntryTerminal(f"  {error["type"]}: {error["message"]}, line {error["line"]}.{error["column"]}"+"\n")
                        frameMainCode.highlightError(error["line"], error["column"])
                    print()
                    for warn in warnings:
                        frameMainCode.addEntryTerminal("  "+warn+"\n")
                else:
                    if outTree.stdout:
                        frameMainCode.addEntryTerminal(f"Terminated with no errors but {len(warnings)} warnings"+"\n")
                        for warn in warnings:
                            frameMainCode.addEntryTerminal("  "+warn+"\n")
                    else:
                        frameMainCode.addEntryTerminal(f"Terminated with no errors or warnings"+"\n")
                    
            else:
                frameMainCode.addEntryTerminal(f"La sentencia no es valida, linea {tokens.line}, col {tokens.column}"+"\n")
                frameMainCode.highlightError(tokens.line, tokens.column)
        else:
            frameMainCode.addEntryTerminal("La gramatica no es valida:")
            frameMainCode.addEntryTerminal(parser)
    else:
        frameMainCode.addEntryTerminal("Error: File not saved\n")
        
    frameMainCode.addEntryTerminal("\n")

frameSuperior = FrameSuperior(ventana)
frameButtons = FrameButtons(ventana)
frameMainCode = FrameMainCode(ventana)
eventMemory = EventMemory(ventana, frameMainCode, frameMainCode.editCode)

# Key Bindings
ventana.bind("<F1>", helpDialog)
ventana.bind("<F2>", newFile)
ventana.bind("<F3>", openFile)
ventana.bind("<F4>", saveFile)
ventana.bind("<F5>", runFile)

ventana.bind("<Control-s>", saveFile)
ventana.bind("<Control-S>", saveFile)

ventana.mainloop()