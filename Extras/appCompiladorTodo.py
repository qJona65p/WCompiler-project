import tkinter as tk
from tkinter import ttk, filedialog
from tkinter import font as tkFont
from functools import partial
import shutil
import re

from lib import analizadorLex

# TO DO:
# Interfaz de nueva gramatica
# selector de gramaticas

grammarRegisterPath = "lib/grammarRegister.txt"
grammarsDirectory = "lib/grammars/"

# Crear ventana
ventana = tk.Tk()
ventana.title("Compilador")
ventana.geometry("1000x600")
ventana.minsize(600, 300)
ventana.iconphoto(True, tk.PhotoImage(file="icons/Pixel2B.png"))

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
helpIcon = tk.PhotoImage(width=16, height=16, file="icons/helpIcon.png")
runIcon = tk.PhotoImage(width=16, height=16, file="icons/runIcon.png")
newIcon = tk.PhotoImage(width=36, height=36, file="icons/plusIcon.png")
openIcon = tk.PhotoImage(width=36, height=36, file="icons/folderIcon.png")
saveIcon = tk.PhotoImage(width=36, height=36, file="icons/diskIcon.png")

class ModalDialogGrammarSelection(tk.Toplevel):
    def __init__(self, parent, grammars, title="Modal Dialog", on_confirm=None):
        super().__init__(parent)
        self.parent = parent
        self.grammars = grammars
        self.title(title)
        self.on_confirm = on_confirm
        self.result = None
        
        self.languageName = "W"
        self.grammarFile = "WGrammar.ebnf"
        self.fileExtension = ".wcode"

        # Configure Modal Window
        self.configure(background=fondoButton)
        self.transient(parent)
        self.grab_set()
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.adjustWindow(480, 300)
        
        # Modal Body
        self.bodyFrame = tk.Frame(self, background=self.cget("bg"))
        self.bodyFrame.pack(padx=5, pady=5, fill=tk.BOTH, expand=True)
        
        self.newGrammarButton = tk.Button(self.bodyFrame, text="Nueva gramatica", command=self.newGrammar)
        self.newGrammarButton.pack(fill="x", pady=5)
        
        self.grammarsFrame = tk.Frame(self.bodyFrame) # , background=self.cget("bg"))
        self.grammarsFrame.pack(fill="both", expand=True)
        
        self.showGrammars(grammars)

        self.buttonFrame = tk.Frame(self, background=self.cget("bg"))
        self.buttonFrame.pack(side="bottom", fill="x", padx=5, pady=5)

        self.confirmButton = tk.Button(self.buttonFrame, text="Confirmar", command=self.confirm)
        self.confirmButton.pack(side="right", padx=5)

        self.cancelButton = tk.Button(self.buttonFrame, text="Cancelar", command=self.cancel)
        self.cancelButton.pack(side="right", padx=5)
    
    def showGrammars(self, grammars):
        print(grammars)
    
    def newGrammar(self):
        languageName = input("lenguaje: ")
        extensionAsoc = input("extension: ")
        grammarNew(languageName, extensionAsoc)
        self.showGrammars()
    
    def adjustWindow(self, width, height):
        self.update_idletasks()
        x = (self.parent.winfo_width() // 2) + self.parent.winfo_x() - (width // 2)
        y = (self.parent.winfo_height() // 2) + self.parent.winfo_y() - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
    
    def confirm(self):
        self.result = True
        if self.on_confirm:
            self.on_confirm()
        self.destroy()

    def cancel(self):
        self.result = False
        self.destroy()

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
        self.grammarName = ""
        self.grammarFileName = ""
        self.grammarExtension = ""
        self.useGrammar = ""
        self.keywordList = ""
        
        self.supFrame = tk.Frame(self.root, bg=fondoSup, height=25)
        
        self.workFileNameLabel = tk.Label(self.supFrame, bg=self.supFrame.cget("bg"), foreground=letrasBlancas, 
                                          font=tabFont, text="Editando: "+self.workFileName)
        self.workFileStatus = tk.Label(self.supFrame, bg=self.supFrame.cget("bg"), foreground=fondoCodigo, 
                                       font=tabFont, text="(No guardado)")
        self.workFileNameLabel.pack(side="left", padx=5)
        self.workFileStatus.pack(side="left")
        
        self.runButton = self.makeButtonFrameSuperior("F5", runIcon, partial(runFile))
        self.helpButton = self.makeButtonFrameSuperior("F1", helpIcon, partial(helpDialog))
        self.useGrammarButton = tk.Button(self.supFrame, text="Lenguaje: Ninguno", font=tabFont, foreground=letrasBlancas, bg=fondoButton, 
                                          activebackground=fondoButtonClick, padx=5, bd = 0, command=partial(grammarSelection))
        self.runButton.pack(side="right")
        self.helpButton.pack(side="right")
        self.useGrammarButton.pack(side="right", padx=3)
        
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

    def updateGrammar(self, name="", filename="", ext=""):
        if name:
            self.grammarName = name
            self.grammarFileName = filename
            self.grammarExtension = ext
            self.useGrammar = grammarsDirectory+self.grammarFileName
            self.keywordList = analizadorLex.getKeywords(self.useGrammar)
            self.useGrammarButton.configure(text="Lenguaje: " + self.grammarName)
            frameMainCode.addEntryTerminal("> Gramatica cargada: " + self.grammarFileName + "\n\n")
    
        else:
            self.grammarName = ""
            self.grammarFileName = ""
            self.grammarExtension = ""
            self.useGrammar = ""
            self.keywordList = ""
            self.useGrammarButton.configure(text="Lenguaje: Ninguno" + self.grammarName)

# Frame izquierdo (Botones)
class FrameButtons():
    def __init__(self, root):
        self.root = root
        self.frameButtons = tk.Frame(self.root, bg=fondoLateral, pady=5)

        self.newButton = self.makeButtonPanelDerecho(self.frameButtons, "Nuevo", newIcon, partial(newFile))
        self.openButton = self.makeButtonPanelDerecho(self.frameButtons, "Abrir", openIcon, partial(openFile))
        self.saveButton = self.makeButtonPanelDerecho(self.frameButtons, "Guardar", saveIcon, partial(saveFile))
        self.grammarNewButton = self.makeButtonPanelDerecho(self.frameButtons, "Nueva Gramatica", helpIcon, partial(grammarNew))
        
        self.grammarNewButton.configure(font=buttonFontSmall)
        
        self.newButton.pack(pady=6, padx=10, fill="x", side="top")
        self.openButton.pack(pady=6, padx=10, fill="x", side="top")
        self.saveButton.pack(pady=6, padx=10, fill="x", side="top")
        #self.grammarNewButton.pack(pady=6, padx=10, fill="x", side="bottom")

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
        ("<F5>", "Comprobar gramatica"),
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
    fileTypes, grammars = getFileTypes(frameSuperior.grammarName)
    
    filePath = filedialog.askopenfilename(title="Selecciona un archivo para abrir", filetypes=fileTypes)
    if filePath:
        print("Selected file:", filePath)
        with open(filePath, "r") as file:
            frameMainCode.editCode.insert("end", file.read())
        frameSuperior.updateFileName(filePath)
        frameMainCode.addEntryTerminal("> Opened file: " + frameSuperior.workFilePath + "\n\n")
        frameSuperior.workFileStatus.configure(foreground=fondoSup)
        
        fileExtension = "."+filePath.split(".")[-1]
        for grammar in grammars:
            grammarData = grammar.split(",")
            if fileExtension in grammarData[2]:
                frameSuperior.updateGrammar(grammarData[0], grammarData[1], grammarData[2])
                break
            else:
                frameSuperior.updateGrammar()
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
        if frameSuperior.grammarName == "":
            fileTypes = getFileTypes()[0]
        else:
            fileTypes = [(frameSuperior.grammarName+" Files", "*"+frameSuperior.grammarExtension)]
        filePathSave = filedialog.asksaveasfilename(
            title="Guardar archivo",
            initialfile=frameSuperior.workFileName,
            filetypes=fileTypes,
            defaultextension="*"+frameSuperior.grammarExtension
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
    if frameSuperior.grammarFileName == "":
        frameMainCode.addEntryTerminal("> ERROR: No hay ninguna gramatica seleccionada\n\n")
        return
    print("runin")
    saved = saveFile()
    
    frameMainCode.addEntryTerminal("> Run file " + frameSuperior.workFilePath +":\n")
    frameMainCode.tabErase()
    if saved:
        parserState, parser = analizadorLex.getLarkParser(frameSuperior.useGrammar)
        if parserState:
            syntaxState, tokens = analizadorLex.verifySyntax(parser, frameSuperior.workFilePath)
            if syntaxState:
                frameMainCode.addEntryTerminal("Parseo correcto, gramatica valida\n")
                for token in tokens:
                    frameMainCode.addEntryTokens(f"Token: {token.value:<{15}} Categoria: {token.type:<{20}} Posicion: {token.end_line}"+"\n")
                frameMainCode.addEntrySimbolos(analizadorLex.tokensToSymbols(tokens))
            else:
                frameMainCode.addEntryTerminal(f"La sentencia no es valida, linea {tokens.line}, col {tokens.column}"+"\n")
                frameMainCode.highlightError(tokens.line, tokens.column)
        else:
            frameMainCode.addEntryTerminal("La gramatica no es valida:")
            frameMainCode.addEntryTerminal(parser)
    else:
        frameMainCode.addEntryTerminal("Error: File not saved\n")
        
    frameMainCode.addEntryTerminal("\n")

def getFileTypes(firstLang=""):
    try:
        with open(grammarRegisterPath, "r") as file:
            grammars = file.readlines()
    except FileNotFoundError:
        grammars = ""
    
    fileTypes = []
    for grammar in grammars:
        grammarData = grammar.split(",")
        fileTypes.append((grammarData[0], grammarData[2]))
        
    if firstLang:
        first = list(filter(lambda x: x[0] == firstLang, fileTypes))
        rest = list(filter(lambda x: x[0] != firstLang, fileTypes))
        fileTypes = first + rest
        fileTypes.append(("All Files", "*.*"))
    else:
        fileTypes.insert(0, ("All Files", "*.*"))
    return fileTypes, grammars

def grammarNew(languageName, extensionAsoc):
    try:
        # Abrir archivo de gramaticas
        with open(grammarRegisterPath, "r") as file:
            registerContent = file.readlines()
        
        newRegGrammar = languageName+","+languageName+"Grammar.ebnf,"+extensionAsoc+"\n"
        if newRegGrammar not in registerContent:
            newGrammarPath = grammarsDirectory+languageName+"Grammar.ebnf"
            grammarPath = filedialog.askopenfilename(title="Selecciona el archivo de gramatica", filetypes=[("EBNF Files", "*.ebnf")])
            if grammarPath:
                # Registrar en el archivo de gramaticas
                registerContent.append(newRegGrammar)
                with open(grammarRegisterPath, "w") as file:
                    print("register granma")
                    for reg in registerContent:
                        file.writelines(reg)
                
                # Copiar la nueva gramatica al directorio de gramaticas
                print("Copied grammar ", grammarPath, " as " + newGrammarPath)
                shutil.copyfile(grammarPath, newGrammarPath)
                frameMainCode.addEntryTerminal("> Gramatica del lenguaje " + languageName + " registrada\n")
            else:
                frameMainCode.addEntryTerminal("> ERROR: No se selecciono ningun archivo\n")
        else:
            frameMainCode.addEntryTerminal("> ERROR: Gramatica del lenguaje " + languageName + " ya existe\n")
        frameMainCode.addEntryTerminal("\n")
    except FileNotFoundError as e:
        # Crear archivo si no existe
        print("creatin granma file")
        with open(grammarRegisterPath, "w") as file:
            pass
        grammarNew()
    
def grammarSelection():
    def getModalValues():
        if modal.result:
            print("selectin granma")
            frameSuperior.updateGrammar(modal.languageName, modal.grammarFile, modal.fileExtension)
            frameMainCode.highlightFile()
    try:
        # Abrir archivo de gramaticas
        with open(grammarRegisterPath, "r") as file:
            grammars = file.readlines()
        print("selectin granma")
        
        # Seleccionar gramatica
        modal = ModalDialogGrammarSelection(ventana, grammars, "Selecciona una gramatica", getModalValues)
        
    except FileNotFoundError as e:
        # Crear archivo si no existe
        print("creatin granma file")
        with open(grammarRegisterPath, "w") as file:
            pass
        grammarSelection()
    except Exception as e:
        print(e)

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