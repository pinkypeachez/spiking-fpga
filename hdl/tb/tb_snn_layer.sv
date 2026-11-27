module tb_snn_layer;
   // 4 zu 1 Architektur
    parameter N_PRE = 3;
    parameter N_POST = 1;
   
    logic clk = 0;
    logic [N_PRE-1:0]          spikes_in;
    logic [N_POST-1:0]         spikes_out; 
        
    snn_layer #(
        .N_PRE      (N_PRE),
        .N_POST     (N_POST),
        .V_W        (18),
        .V_FRAC     (10),
        .V_TH_RAW   (1 << 14), // ich habe es auf 14 statt V_FRAC gesetzt da ich di escwelle kuenstlich erhoehen woltle
        .W_W        (8),
        .W_FRAC     (7),
        .I_W        (18),
        .I_FRAC     (10)
    ) layer_dut (
        .clk (clk),
        .spikes_in (spikes_in),
        .spikes_out (spikes_out)
        );
        
     always #5 clk = ~clk;
     
     int SIM_LEN = 20;
     initial begin
      spikes_in = '1;
      repeat (SIM_LEN) begin
        @(posedge clk);
        #1;
        $display("i_decayed=%0d i_next=%0d  v_decayed=%0d v_next=%0d i_syn=%0d  v_mem=%0d  spike=%b",
                 layer_dut.lif.i_decayed,
                 layer_dut.lif.i_next,
                                  
                 layer_dut.lif.v_decayed,
                 layer_dut.lif.v_next,
                 
                 layer_dut.lif.i_syn,
                 layer_dut.lif.v_mem,
                 
                 
                 spikes_out);
      end
      $finish;
     end 

endmodule
