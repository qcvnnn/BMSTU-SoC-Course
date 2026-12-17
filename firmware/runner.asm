; Entire game logic runs on H32. R1 obstacle, R2 jump ticks, R3 score.
reset_game:
LI R1, 15
LI R2, 0
LI R3, 0
LI R7, 61440
LOAD R4, R7, 32
STORE R3, R0, 200
STORE R3, R0, 201
JMP render
poll:
LOAD R5, R7, 0
STORE R5, R7, 1
LI R6, 16
AND R6, R5, R6
BNE R6, R0, reset_game
LI R6, 1
AND R6, R5, R6
BEQ R6, R0, timer
BNE R2, R0, timer
LI R2, 4
JMP render
timer:
LOAD R5, R7, 32
SUB R6, R5, R4
SPEED_ACCEL R5, R3
STORE R5, R0, 204
BLTU R6, R5, poll
LOAD R4, R7, 32
ADDI R1, R1, -1
BEQ R2, R0, collision_check
ADDI R2, R2, -1
collision_check:
LI R5, 1
BNE R1, R5, no_collision
BEQ R2, R0, lost
no_collision:
BNE R1, R0, jump_decay
LI R1, 15
LI R5, 65535
BEQ R3, R5, jump_decay
ADDI R3, R3, 1
STORE R3, R0, 200
jump_decay:
render:
STORE R2, R0, 202
STORE R1, R0, 203
STORE R4, R0, 205
LI R5, 0
LI R6, 32
clear:
STORE R6, R5, 2048
ADDI R5, R5, 1
LI R6, 16
BLTU R5, R6, clear_space
JMP draw
clear_space:
LI R6, 32
JMP clear
draw:
LI R6, 68
BEQ R2, R0, grounded
LI R6, 94
grounded:
STORE R6, R0, 2049
LI R6, 35
STORE R6, R1, 2048
STORE R3, R7, 33
JMP poll
lost:
LI R5, 1
STORE R5, R0, 201
LI R5, 88
STORE R5, R0, 2049
STORE R3, R7, 33
wait_restart:
LOAD R5, R7, 0
STORE R5, R7, 1
LI R6, 16
AND R5, R5, R6
BEQ R5, R0, wait_restart
JMP reset_game
