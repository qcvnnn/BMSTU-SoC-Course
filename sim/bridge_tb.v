`timescale 1ns/1ps
// Blocking command protocol is outside synthesizable RTL. Host sends cycles/mask.
module bridge_tb;
reg clk=0,reset=1;
reg [4:0] buttons=0;
reg [3:0] debug_index=0;
wire [31:0] debug_cell,pc,frame_seq,timer_ms,score,game_over,level_r,level_g,level_b,retired;
wire [2:0] rgb;
wire halted,fault;
`ifndef FW
`define FW "firmware/runner.hex"
`endif
soc_top #(`FW,100) dut(clk,reset,buttons,debug_index,debug_cell,pc,frame_seq,timer_ms,
 score,game_over,level_r,level_g,level_b,rgb,halted,fault,retired);
integer fd,rc,steps,mask,i,j;
integer capture_index;
reg [31:0] published_seq=0;
reg [31:0] published_frame[0:15];
reg [31:0] published_jump=0,published_obstacle=15,published_delay=200,published_step_ms=0;
always @(negedge clk) begin
  if(reset) begin
    published_seq=0;
    for(capture_index=0;capture_index<16;capture_index=capture_index+1) published_frame[capture_index]=32;
  end else if(frame_seq!=published_seq) begin
    published_seq=frame_seq;
    published_jump=dut.mem.ram[202];
    published_obstacle=dut.mem.ram[203];
    published_delay=dut.mem.ram[204];
    published_step_ms=dut.mem.ram[205];
    for(capture_index=0;capture_index<16;capture_index=capture_index+1)
      published_frame[capture_index]=dut.mem.display[capture_index];
  end
end
initial begin
  repeat(2) begin #5 clk=1;#5 clk=0;end
  reset=0;
  fd=32'h80000000; // Icarus/VPI standard-input descriptor; works with a pipe.
  forever begin
    rc=$fscanf(fd,"%d %d",steps,mask);
    if(rc!=2 || steps<0) $finish;
    for(i=0;i<steps;i=i+1) begin
      buttons=i==0 ? mask : 0;
      #5 clk=1;#5 clk=0;
    end
    buttons=0;
    $write("STATE %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",timer_ms,pc,score,game_over,level_r,level_g,level_b,halted,fault,retired);
    for(j=0;j<16;j=j+1) $write(" %0d",published_frame[j]);
    $write(" %0d %0d %0d %0d",published_jump,published_obstacle,published_delay,published_step_ms);
    $write("\n");$fflush();
  end
end
endmodule
