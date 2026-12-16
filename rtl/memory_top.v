module Memory_Top #(parameter ROM_FILE="firmware/search.hex", parameter TIMER_DIV=100)
 (input clk,reset,input [31:0] pc,address,write_data,input write_enable,
 input [4:0] buttons,input [3:0] debug_index,
 output [31:0] instruction,read_data,debug_cell,
 output reg [2:0] rgb,output reg [31:0] frame_seq,timer_ms,
 output [31:0] debug_score,debug_game_over,debug_r,debug_g,debug_b);
reg [31:0] rom[0:1023];
reg [31:0] ram[0:255];
reg [31:0] display[0:15];
reg [4:0] events;
reg [31:0] divider;
integer i;
initial begin
  for(i=0;i<1024;i=i+1) rom[i]=32'hff000000;
  $readmemh(ROM_FILE,rom);
end
assign instruction=pc<1024 ? rom[pc[9:0]] : 32'hfe000000;
assign debug_cell=display[debug_index];
assign debug_score=ram[200];
assign debug_game_over=ram[201];
assign debug_r=ram[210]; assign debug_g=ram[211];assign debug_b=ram[212];
assign read_data=address<256 ? ram[address[7:0]] :
  address>=32'h800 && address<=32'h80f ? display[address[3:0]] :
  address==32'hf000 ? {27'd0,events} :
  address==32'hf010 ? {29'd0,rgb} :
  address==32'hf020 ? timer_ms : address==32'hf021 ? frame_seq : 0;
always @(posedge clk) begin
  if(reset) begin
    events<=0;rgb<=0;frame_seq<=0;timer_ms<=0;divider<=0;
    for(i=0;i<256;i=i+1) ram[i]<=0;
    for(i=0;i<16;i=i+1) display[i]<=32'd32;
  end else begin
    // New input wins over simultaneous acknowledgement.
    events <= (events & ~(write_enable && address==32'hf001 ? write_data[4:0] : 5'd0)) | buttons;
    if(divider==TIMER_DIV-1) begin divider<=0;timer_ms<=timer_ms+1;end
    else divider<=divider+1;
    if(write_enable) begin
      if(address<256) ram[address[7:0]]<=write_data;
      else if(address>=32'h800 && address<=32'h80f) display[address[3:0]]<=write_data;
      else if(address==32'hf010) rgb<=write_data[2:0];
      else if(address==32'hf021) frame_seq<=frame_seq+1;
    end
  end
end
endmodule
