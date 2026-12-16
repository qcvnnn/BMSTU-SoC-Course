; 16 PWM phases. Each channel cycles 0,4,8,12,16,0 on its button.
LI R1, 0
LI R2, 0
LI R3, 0
LI R4, 0
LI R7, 61440
loop:
LOAD R5, R7, 0
STORE R5, R7, 1
LI R6, 2
AND R6, R5, R6
BEQ R6, R0, green
ADDI R1, R1, 4
LI R6, 17
BLTU R1, R6, green
LI R1, 0
green:
LI R6, 4
AND R6, R5, R6
BEQ R6, R0, blue
ADDI R2, R2, 4
LI R6, 17
BLTU R2, R6, blue
LI R2, 0
blue:
LI R6, 8
AND R6, R5, R6
BEQ R6, R0, output
ADDI R3, R3, 4
LI R6, 17
BLTU R3, R6, output
LI R3, 0
output:
STORE R1, R0, 210
STORE R2, R0, 211
STORE R3, R0, 212
LI R5, 0
BLTU R4, R1, red_on
JMP green_test
red_on:
LI R5, 1
green_test:
BLTU R4, R2, green_on
JMP blue_test
green_on:
ADDI R5, R5, 2
blue_test:
BLTU R4, R3, blue_on
JMP publish
blue_on:
ADDI R5, R5, 4
publish:
STORE R5, R7, 16
STORE R4, R0, 213
ADDI R4, R4, 1
LI R6, 15
AND R4, R4, R6
JMP loop
