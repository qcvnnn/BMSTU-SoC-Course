; RAM[0..19]: long sequence, RAM[32..34]: pattern, RAM[64]: result.
; Each byte occupies the low 8 bits of a 32-bit word.
LI R1, 0
LI R6, 18
outer:
LI R2, 0
inner:
ADD R3, R1, R2
LOAD R4, R3, 0
LOAD R5, R2, 32
BNE R4, R5, next
ADDI R2, R2, 1
LI R7, 3
BLTU R2, R7, inner
STORE R1, R0, 64
HALT
next:
ADDI R1, R1, 1
BLTU R1, R6, outer
LI R1, 65535
STORE R1, R0, 64
HALT
