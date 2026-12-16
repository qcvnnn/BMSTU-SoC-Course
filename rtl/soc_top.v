module soc_top #(parameter ROM_FILE="firmware/search.hex",parameter TIMER_DIV=100)
 (input clk,reset,input [4:0] buttons,input [3:0] debug_index,
 output [31:0] debug_cell,pc,frame_seq,timer_ms,score,game_over,level_r,level_g,level_b,
 output [2:0] rgb,output halted,fault,output [31:0] retired);
wire [31:0] instruction,read_data,address,write_data;
wire write_enable;
CPU_Core cpu(clk,reset,instruction,read_data,pc,address,write_data,write_enable,halted,fault,retired);
Memory_Top #(ROM_FILE,TIMER_DIV) mem(clk,reset,pc,address,write_data,write_enable,
  buttons,debug_index,instruction,read_data,debug_cell,rgb,frame_seq,timer_ms,
  score,game_over,level_r,level_g,level_b);
endmodule
