module Register_File(input clk,reset,we, input [3:0] wa,ra,rb,
  input [31:0] wd, output [31:0] a,b);
reg [31:0] regs[0:7];
integer i;
assign a=(ra<8 && ra!=0) ? regs[ra[2:0]] : 0;
assign b=(rb<8 && rb!=0) ? regs[rb[2:0]] : 0;
always @(posedge clk) begin
  if(reset) for(i=0;i<8;i=i+1) regs[i]<=0;
  else if(we && wa!=0 && wa<8) regs[wa[2:0]]<=wd;
end
endmodule
