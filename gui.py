import tkinter as tk
from tkinter import filedialog
import cpu
import time
from PIL import Image, ImageTk
import numpy as np

#-------------------------------------------------GUI Commands-------------------------------------------------#
def openFile():
    global rom_data, load_flag

    file_path = filedialog.askopenfilename(title = 'Select File', initialdir = 'C:/Users/me/Desktop/Roms')
    if file_path:
        with open(file_path, 'rb') as file:
            load_flag = 0
            rom_data = file.read()
            cpu.Memory[cpu.PC:cpu.PC + len(rom_data)] = rom_data
            root.after(1000, timers)
            root.after(1000, gameLoop)

def loadNew():
    global load_flag

    load_flag = 1
    reset()
    openFile()

def reset():
    global game_id, timer_id, cycles, pause_flag, increment_flag, elapsed_time

    root.after_cancel(timer_id)
    root.after_cancel(game_id)
    game_screen.delete("all")
    cpu.PC = 0x200
    if load_flag == 0:
        cpu.Memory[cpu.PC:cpu.PC + len(rom_data)] = rom_data
    cpu.I = 0
    cpu.V = [0] * 16
    cpu.Memory[0x50:0x50 + len(cpu.Font)] = cpu.Font
    cpu.Display = np.zeros((32, 64), dtype = np.uint8)
    cpu.display_flag = 0
    cpu.Stack = []
    cpu.Delay = 0
    cpu.Sound = 0
    cycles = 0
    game_id = 0
    elapsed_time = 0
    pause_flag = 0
    increment_flag = 0
    pause_button.config(text="PAUSE")
    increment_button.config(state="disabled")
    if load_flag == 0:
        root.after(100, timers)
        root.after(100, gameLoop)

def debugger():
    global debugger_flag

    debugger_flag ^= 1

    if debugger_flag == 0:
        debugger_canvas.place_forget()
        memory_canvas.place_forget()
        pause_button.place_forget()
        increment_button.place_forget()
        root.geometry ("532x276")

    if debugger_flag == 1:
        root.geometry("1054x542")
        debugger_canvas.place(x=532, y=10)
        memory_canvas.place(x=10, y=276)
        pause_button.place(x=532, y=370, width=256, height=50)
        increment_button.place(x=532, y=430, width=256, height=50)

def quirk_toggle():
    selected = [quirk for quirk, var in quirks_dict.items() if var.get()]
    for i in cpu.quirk_dict:
        if i in selected:
            cpu.quirk_dict[i] = True
        else:
            cpu.quirk_dict[i] = False

#-------------------------------------------------Debugger Buttons-------------------------------------------------#
def pauseGame():
    global pause_flag
    global game_id
    global increment_flag

    if pause_flag == 0:
        pause_flag = 1
        increment_flag = 1
        pause_button.config(text="RESUME")
        increment_button.config(state="normal")
        root.after_cancel(game_id)
    elif pause_flag == 1:
        pause_flag = 0
        increment_flag = 0
        pause_button.config(text="PAUSE")
        increment_button.config(state="disabled")
        gameLoop()

def incrementCycle():
    gameLoop()

#-------------------------------------------------Background Operations-------------------------------------------------#
def keyPress(event):
    key = event.char.lower()
    if key in cpu.key_map:
        cpu.key_state[cpu.key_map[key]] = True

def keyRelease(event):
    key = event.char.lower()
    if key in cpu.key_map:
        cpu.key_state[cpu.key_map[key]] = False

def timers():
    global prev_time
    global elapsed_time
    global timer_id

    curr_time = time.perf_counter()
    if curr_time - prev_time >= 1/60:
        other_time = elapsed_time
        elapsed_time += curr_time - prev_time
        ticks = int(elapsed_time*60) - int(other_time*60)

        if cpu.Delay > 0:
            cpu.Delay = max(0, cpu.Delay - ticks)
        if cpu.Sound > 0:
            cpu.Sound = max(0, cpu.Sound - ticks)
        prev_time = curr_time
    
        if cpu.Sound == 0:
            pass
    timer_id = root.after(1, timers)

def draw():
    pil_img = Image.fromarray(cpu.Display)
    scale_img = pil_img.resize((512, 256))
    game_img = ImageTk.PhotoImage(image=scale_img)
    game_screen.delete("all")
    game_screen.create_image(0, 0, image=game_img, anchor="nw")
    game_screen.image = game_img

#-------------------------------------------------Game Loop-------------------------------------------------#
def gameLoop():
    global memory_page
    global increment_flag
    global debugger_flag
    global cycles
    global game_id

    instruction = cpu.Fetch(cpu.Memory)
    cpu.DecodeExecute(instruction)
    cycles += 1

    if cpu.display_flag == 1:
        draw()
        cpu.display_flag = 0

    if debugger_flag == 1:
        curr_keys = []
        for key_val in cpu.key_state:
            if cpu.key_state[key_val] == True:
                key_letter = list(cpu.key_map.keys())[list(cpu.key_map.values()).index(key_val)]
                curr_keys.append(key_letter)
        debugger_update = f"""Program Counter: {hex(cpu.PC)}\n
        I: {hex(cpu.I)}\n
        Instruction: {hex(instruction)}\n
        Stack: {cpu.Stack}\n
        V: {cpu.V}\n
        Keys: {curr_keys}\n
        Delay Timer: {cpu.Delay}\n
        Sound Timer: {cpu.Sound}\n
        Display Flag: {cpu.display_flag}\n
        Cycles: {cycles}
        """
        debugger_canvas.itemconfig(debugger_item, text=debugger_update)

        for (page_start, page_end), page in memory_page.items():
            if page_start <= cpu.PC < page_end:
                memory_update = f"{page}\n{cpu.Memory[page_start:page_end].hex(' ')}"
        memory_canvas.itemconfig(memory_item, text=memory_update)

    if increment_flag == 0:
        game_id = root.after(1, gameLoop)
    else:
        game_id = root.after(1000, gameLoop)
        root.after_cancel(game_id)

#-------------------------------------------------GUI Initializations-------------------------------------------------#
root = tk.Tk()
root.title("Chip 8 Emulator")
root.geometry("532x276")

menubar = tk.Menu(root)

file = tk.Menu(menubar, tearoff = 0)
menubar.add_cascade(label = 'File', menu = file)
file.add_command(label = 'Open', command = openFile)
file.add_command(label = 'Load New', command = loadNew)
file.add_command(label = 'Reset', command = reset)
file.add_separator()
file.add_command(label = 'Exit', command = root.destroy)

options = tk.Menu(menubar, tearoff = 0)
menubar.add_cascade(label = 'Options', menu = options)
options.add_command(label = 'Debugger', command = debugger)

quirks = ["Shift", "Jump with Offset", "Add to Index", "Store and Load Memory"]
quirks_dict = {quirk: tk.BooleanVar() for quirk in quirks}
quirk_menu = tk.Menu(options, tearoff = 0)
for quirk in quirks:
    quirk_menu.add_checkbutton(label = quirk, variable = quirks_dict[quirk], command = quirk_toggle)
options.add_cascade(label = 'Quirks', menu = quirk_menu)

root.config(menu = menubar)

game_screen = tk.Canvas(root, width=512, height=256, bg="black")
game_screen.place(x=10, y=10)

prev_time = time.perf_counter()
elapsed_time = 0

debugger_flag = 0
debugger_canvas = tk.Canvas(root, width=512, height=350, bg="navy")
debugger_canvas.place(x=532, y=10)
debugger_text = f"""Program Counter: {cpu.PC}\n
I: {cpu.I}\n
Instruction: \n
Stack: \n
V: \n
Keys: \n
Delay Timer: \n
Sound Timer: \n
Display Flag: {cpu.display_flag}\n
Cycles:
"""
debugger_item = debugger_canvas.create_text(5, 5, text=debugger_text, width=512, anchor="nw", fill="snow", font=("Arial", 10))
cycles = 0

memory_canvas = tk.Canvas(root, width=512, height=256, bg="navy")
memory_canvas.place(x=10, y=276)
memory_text = f""
memory_item = memory_canvas.create_text(5, 5, text=memory_text, width=512, anchor="nw", fill="snow", font=("Arial", 10))
memory_page = {(0x50, 0x9F): "Font: 0x50-0x9F",
               (0x200, 0x304): "Game Page 1: 0x200-0x303",
               (0x304, 0x408): "Game Page 2: 0x304-0x407",
               (0x408, 0x512): "Game Page 3: 0x408-0x511",
               (0x512, 0x616): "Game Page 4: 0x512-0x615",
               (0x616, 0x720): "Game Page 5: 0x616-0x719",
               (0x720, 0x824): "Game Page 6: 0x720-0x823",
               (0x824, 0x928): "Game Page 7: 0x824-0x927",
               (0x928, 0xA32): "Game Page 8: 0x928-0xA31",
               (0xA32, 0xB36): "Game Page 9: 0xA32-0xB35",
               (0xB36, 0xC40): "Game Page 10: 0xB36-0xC39",
               (0xC40, 0xD44): "Game Page 11: 0xC40-0xD43",
               (0xD44, 0xE48): "Game Page 12: 0xD44-0xE47",
               (0xE48, 0xF52): "Game Page 13: 0xE48-0xF51",
               (0xF52, 0x1000): "Game Page 14: 0xF52-0xFFF"}

pause_button = tk.Button(root, text="PAUSE", command=pauseGame)
pause_button.place(x=532, y=370, width=256, height=50)
pause_flag = 0
game_id = 0
timer_id = 0
increment_flag = 0
rom_data = 0
load_flag = 0

increment_button = tk.Button(root, text="INCREMENT CYCLE", state="disabled", command=incrementCycle)
increment_button.place(x=532, y=430, width=256, height=50)

debugger_canvas.place_forget()
memory_canvas.place_forget()
pause_button.place_forget()
increment_button.place_forget()

root.bind("<KeyPress>", keyPress)
root.bind("<KeyRelease>", keyRelease)

root.mainloop()