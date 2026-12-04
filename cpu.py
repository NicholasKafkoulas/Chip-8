import numpy as np
import random

#-------------------------------------------------Initializations-------------------------------------------------#
Memory = bytearray(4096)
PC = 0x200  #Memory starts at 0x200 upon loading a program
I = 0   #Index register (16bit)
V = [0] * 16    #16 V-registers (8bit)

Font = [0xF0, 0x90, 0x90, 0x90, 0xF0,
        0x20, 0x60, 0x20, 0x20, 0x70,
        0xF0, 0x10, 0xF0, 0x80, 0xF0,
        0xF0, 0x10, 0xF0, 0x10, 0xF0,
        0x90, 0x90, 0xF0, 0x10, 0x10,
        0xF0, 0x80, 0xF0, 0x10, 0xF0,
        0xF0, 0x80, 0xF0, 0x90, 0xF0,
        0xF0, 0x10, 0x20, 0x40, 0x40,
        0xF0, 0x90, 0xF0, 0x90, 0xF0,
        0xF0, 0x90, 0xF0, 0x10, 0xF0,
        0xF0, 0x90, 0xF0, 0x90, 0x90,
        0xE0, 0x90, 0xE0, 0x90, 0xE0,
        0xF0, 0x80, 0x80, 0x80, 0xF0,
        0xE0, 0x90, 0x90, 0x90, 0xE0,
        0xF0, 0x80, 0xF0, 0x80, 0xF0,
        0xF0, 0x80, 0xF0, 0x80, 0x80]

Memory[0x50:0x50 + len(Font)] = Font    #Fonts reside in bytes 0x50-0x9F in the memory

Display = np.zeros((32, 64), dtype = np.uint8)    #64 pixel wide and 32 pixel tall display
display_flag = 0

Stack = []  #Stack is uncapped, but on actual Chip-8 hardware it's a 12-level stack

key_state = {i:False for i in range(16)}

key_map = {'1':0x01, '2':0x02, '3':0x03, '4':0x0C,
           'q':0x04, 'w':0x05, 'e':0x06, 'r':0x0D,
           'a':0x07, 's':0x08, 'd':0x09, 'f':0x0E,
           'z':0x0A, 'x':0x00, 'c':0x0B, 'v':0x0F}

Delay = 0   #8-bit Delay Timer 
Sound = 0   #8-bit Sound Timer

quirk_dict = {"Shift": False,
              "Jump with Offset": False,
              "Add to Index": False,
              "Store and Load Memory": False}

#-------------------------------------------------Opcodes-------------------------------------------------#
def ClearScreenOrReturnFromSubroutine(X, Y, N, NN, NNN):
    global PC
    global display_flag
    if NN == 0xE0:
        Display[:] = np.uint8(0)
        display_flag = 1
    elif NN == 0xEE:
        PC = Stack.pop(-1)

def JumpToMemory(X, Y, N, NN, NNN):
    global PC
    PC = NNN

def JumpToSubroutine(X, Y, N, NN, NNN):
    global PC
    Stack.append(PC)
    PC = NNN

def SkipInstructionIfEqual(X, Y, N, NN, NNN):
    global PC
    if V[X] == NN:
        PC += 2

def SkipInstructionIfNotEqual(X, Y, N, NN, NNN):
    global PC
    if V[X] != NN:
        PC += 2

def SkipInstructionIfVXEqualVY(X, Y, N, NN, NNN):
    global PC
    if V[X] == V[Y]:
        PC += 2

def SetVXToNN(X, Y, N, NN, NNN):
    V[X] = NN

def AddNNToVX(X, Y, N, NN, NNN):
    V[X] = (V[X] + NN) & 0x00FF

def ArithmeticAndLogic(X, Y, N, NN, NNN):
    arithmetic_and_logic_dict[N](X, Y)

def SkipInstructionIfVXNotVY(X, Y, N, NN, NNN):
    global PC
    if V[X] != V[Y]:
        PC += 2

def SetIndex(X, Y, N, NN, NNN):
    global I
    I = NNN

def JumpWithOffset(X, Y, N, NN, NNN):
    global PC
    if quirk_dict["Jump with Offset"] == False:
        PC = NNN + V[0]
    else:
        PC = NNN + V[X]

def Random(X, Y, N, NN, NNN):
    random_byte = random.randint(0, 255)
    V[X] = random_byte & NN

def Draw(X, Y, N, NN, NNN):
    global I
    global display_flag
    x_coordinate = V[X] % 64
    y_coordinate = V[Y] % 32
    V[0x0F] = 0
    for n in range(0, N):
        y_val = y_coordinate + n
        if y_val >= 32:
            continue
        n_byte = Memory[I + n]
        for shift in range(0, 8):
            bit = n_byte & (0b10000000 >> shift)
            if bit != 0:
                x_val = x_coordinate + shift
                if x_val >= 64:
                    continue
                if Display[y_val, x_val] == np.uint8(255):
                    V[0x0F] = 1
                Display[y_val, x_val] ^= np.uint(255)
    display_flag = 1

def SkipIfKey(X, Y, N, NN, NNN):
    global PC
    if NN == 0x9E:
        if V[X] in key_state:
            if key_state[V[X]] == True:
                PC += 2
    elif NN == 0xA1:
        if V[X] in key_state:
            if key_state[V[X]] == False:
                PC += 2

def FOpcodes(X, Y, N, NN, NNN):
    f_dict[NN](X)

def Set(X, Y):
    V[X] = V[Y]

def BinaryOr(X, Y):
    V[X] = V[X] | V[Y]

def BinaryAnd(X, Y):
    V[X] = V[X] & V[Y]

def LogicalXOR(X, Y):
    V[X] = V[X]^V[Y]

def Add(X, Y):
    overflow_add = V[X] + V[Y]
    V[X] = (overflow_add) & 0x00FF
    if overflow_add > 255:
        V[0x0F] = 1
    else:
        V[0x0F] = 0

def SubtractVYFromVX(X, Y):
    overflow_sub = V[X] - V[Y]
    if overflow_sub >= 0:
        V[X] = overflow_sub
        V[0x0F] = 1
    else:
        V[X] = (255 + 1) - abs(overflow_sub)
        V[0x0F] = 0

def ShiftRight(X, Y):
    if quirk_dict["Shift"] == False:
        V[X] = V[Y]
    right_shift = V[X] & 0b00000001
    V[X] = V[X] >> 1
    V[0x0F] = right_shift

def SubtractVXFromVY(X, Y):
    overflow_sub = V[Y] - V[X]
    if overflow_sub >= 0:                        
        V[X] = overflow_sub
        V[0x0F] = 1
    else:
        V[X] = (255 + 1) - abs(overflow_sub)
        V[0x0F] = 0

def ShiftLeft(X, Y):
    if quirk_dict["Shift"] == False:
        V[X] = V[Y]
    left_shift = (V[X] & 0b10000000) >> 7
    V[X] = (V[X] << 1) & 0x00FF
    V[0x0F] = left_shift

def VXEqualDelay(X):
    global Delay
    V[X] = Delay

def DelayEqualVX(X):
    global Delay
    Delay = V[X]

def SoundEqualVX(X):
    global Sound
    Sound = V[X]

def AddToIndex(X):
    global I
    I = (I + V[X]) & 0xFFFF
    if quirk_dict["Add to Index"] == True:
        if (I + V[X]) > 0x0FFF:
            V[0x0F] = 1

def WaitForKey(X):
    global PC
    if all(key is False for key in key_state.values()):
        PC -= 2
    else:
        for key in key_state:
            if key_state[key] == True:
                V[X] = key
 
def FontCharacter(X):
    global I
    I = (V[X] & 0x0F) * 5 + 0x50

def BinaryCodedDecimalConversion(X):
    global I
    hundredth = V[X] // 100
    tenth = (V[X] // 10) % 10
    oneth = V[X] % 10
    Memory[I] = hundredth
    Memory[I+1] = tenth
    Memory[I+2] = oneth

def StoreMemory(X):
    global I
    for x in range(0, X+1):
        if quirk_dict["Store and Load Memory"] == False:
            Memory[I] = V[x]
            I += 1
        else:
            Memory[I+x] = V[x]

def LoadMemory(X):
    global I
    for x in range(0, X+1):
        if quirk_dict["Store and Load Memory"] == False:
            V[x] = Memory[I]
            I += 1
        else:
            V[x] = Memory[I+x]

#-------------------------------------------------Opcode Dictionaries-------------------------------------------------#
first_nibble_dict = {0x0: ClearScreenOrReturnFromSubroutine,
                     0x1: JumpToMemory,
                     0x2: JumpToSubroutine,
                     0x3: SkipInstructionIfEqual,
                     0x4: SkipInstructionIfNotEqual,
                     0x5: SkipInstructionIfVXEqualVY,
                     0x6: SetVXToNN,
                     0x7: AddNNToVX,
                     0x8: ArithmeticAndLogic,
                     0x9: SkipInstructionIfVXNotVY,
                     0xA: SetIndex,
                     0xB: JumpWithOffset,
                     0xC: Random,
                     0xD: Draw,
                     0xE: SkipIfKey,
                     0xF: FOpcodes}

arithmetic_and_logic_dict = {0x0: Set,
                             0x1: BinaryOr,
                             0x2: BinaryAnd,
                             0x3: LogicalXOR,
                             0x4: Add,
                             0x5: SubtractVYFromVX,
                             0x6: ShiftRight,
                             0x7: SubtractVXFromVY,
                             0xE: ShiftLeft}

f_dict = {0x07: VXEqualDelay,
          0x15: DelayEqualVX,
          0x18: SoundEqualVX,
          0x1E: AddToIndex,
          0x0A: WaitForKey,
          0x29: FontCharacter,
          0x33: BinaryCodedDecimalConversion,
          0x55: StoreMemory,
          0x65: LoadMemory}

#-------------------------------------------------Fetch, Decode, Execute Opcodes-------------------------------------------------#
def Fetch (Memory):
    global PC

    byte_one = Memory[PC]
    byte_two = Memory[PC+1]
    instruction = (byte_one << 8) | byte_two
    PC += 2
    return instruction

def DecodeExecute (instruction):
    first_nibble = instruction >> 12
    X = (instruction & 0x0F00) >> 8
    Y = (instruction & 0x00F0) >> 4
    N = instruction & 0x000F
    NN = instruction & 0x00FF
    NNN = instruction & 0x0FFF

    first_nibble_dict[first_nibble](X, Y, N, NN, NNN)