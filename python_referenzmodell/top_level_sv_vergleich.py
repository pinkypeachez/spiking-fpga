import numpy as np

# =====================================================================
# GOLDEN MODEL (bitgenau zu SystemVerilog)
#
# Hinweis!!! Dieses Modell ist absichtlich NICHT elegant/vektorisiert!!!
# Es bildet die .sv FPGA Implementierug 1 zu 1 nach (gleiche Schleifen,
# Zwischenvariablen, shifts), damit testbench Simulationswerte exakt verglichen werden koennen.
# Eine schnellere/bessere python Implementierung wuerde das Bit-Verhalten (Rundung, Saettigung)
# nicht exakt reproduzieren.
# =====================================================================


N_PRE, N_POST = 3, 1
# die Werte sind zwar in Fixpoint (Qint.frac) Format (inkl Vorzeichenbit), aber hardware rechnet
# intern wie mit normalen signed ints,  Kommastelle ist nur Konvention
V_W, V_FRAC = 18, 10
I_W, I_FRAC = 18, 10
W_W, W_FRAC = 8, 7
#V_TH_RAW = 1 << V_FRAC   # das waere korrekt 1.0 in Fixed Point, aber die Dynamik ist langweilig
#da LIF Neuron mit dieser Schwelle schon im naechsten Zeitschritt feuert, deswegen checke ich Neuron Dynamik
# mit Groesseren Threshold, zB 1 << 14 (UEBERGANGSLOESUNG!!!!!!!)
V_TH_RAW = 1 << 14

def sat_limits(width):
    """Zweierkomplement Grenzen: MAX = 2^(w-1)-1, MIN = -2^(w-1)"""
    return 2**(width - 1) - 1, -(2**(width - 1))

#die Werte sind zwar in Fixpoint (Qint.frac) Format, aber Hardware behandelt sie bei zB Addition wie int
I_MAX, I_MIN = sat_limits(I_W)
WEIGHT_MAX = 2**(W_W-1)-1

FORMAT_SHIFT = I_FRAC - W_FRAC # Ausrichtung von Q.1.7 auf Q8.10


# synapse als funktion implementiert, da rein kombinatorische logik
def synapse(bitvector, weight_matrix):
    n_pre, n_post = weight_matrix.shape
    output_current = np.zeros(n_post, dtype=np.int64)
    for post in range(n_post):
        acc = 0
        for pre in range(n_pre):
            if bitvector[pre]:
                shifted_w = int(weight_matrix[pre, post]) << FORMAT_SHIFT
                # in .sv: Summe mit 1 zusaetlichen Bit, dann Saettigung
                # in python reicht der direkte Vergleich mit I_MAX / I_MIN.
                s = acc + shifted_w
                acc = max(I_MIN, min(I_MAX, s))
        output_current[post] = acc
    return output_current

# LIF neuron ist als Klasse implementiert, weil Neuron Zustaende in Registern haelt 
# update() entspricht EINEM Taktzyklus!
class LIF():
    def __init__(self, V_W, I_W, v_th_raw):
        self.V_MAX, self.V_MIN = sat_limits(V_W)
        self.I_MAX, self.I_MIN = sat_limits(I_W)

        self.v_th = v_th_raw
        self.v_reset = 0

        # Membranzerfall: exp zerfall als Summe von bitshifts statt Multiplikation mit Konstante
        # v_decayed = v - v >> 4 - v >> 5
        self.v_decay_shift_1 = 4 
        self.v_decay_shift_2 = 5

        # Exponentielle Synapse: Zerfall des synaptischen Stroms
        self.i_decay_shift_1 = 1
        self.i_decay_shift_2 = 3
        self.i_decay_shift_3 = 5

        # register
        self.v_mem = 0
        self.spike = 0
        self.i_syn = 0
          
    def check_threshold(self):
            if self.v_next >= self.v_th:
                self.intern_spike = 1
            else: self.intern_spike = 0

# update() entspriht einem Takt
    def update(self, input_current):
        

        # kombinatorischer Teil (always_comb)
        # >> auf python ints ist arithmetisch (Vorzeichen bleibt), entspricht  >>> in .sv
        i_decayed = self.i_syn - (self.i_syn >> self.i_decay_shift_1) - (self.i_syn >> self.i_decay_shift_2) - (self.i_syn >> self.i_decay_shift_3) 

        i_next = input_current + i_decayed
        i_next = max(self.I_MIN, min(self.I_MAX, i_next)) #Saettigung

        v_decayed = self.v_mem - (self.v_mem >> self.v_decay_shift_1) - (self.v_mem >> self.v_decay_shift_2)

        v_next = v_decayed + i_next
        v_next = max(self.V_MIN, min(self.V_MAX, v_next))#Saettigung

        intern_spike = int(v_next >= self.v_th)

        #Werte VOR der Taktflanke 
        log = dict(i_decayed=i_decayed, i_next=i_next, v_decayed=v_decayed,
                   v_next=v_next, i_syn=self.i_syn, v_mem=self.v_mem,
                   spike=self.spike)

        # sequentieller Teil (always_ff @(posedge clk)): die Werte aus Takt davor werden uebernommen
        self.i_syn = i_next
        self.v_mem = self.v_reset if intern_spike else v_next
        self.spike = intern_spike
        return log    

# SIMULATION
SIM_LEN = 20

bitvector = np.ones(shape=(N_PRE,N_POST), dtype=bool)
weight_matrix = np.full(shape=(N_PRE, N_POST), fill_value=WEIGHT_MAX, dtype=np.int64)

neuron = LIF(V_W, I_W,V_TH_RAW)
for t in range(SIM_LEN):
  output_current = int(synapse(bitvector, weight_matrix)[0])   #nur N_POST= 1 !!!
  log = neuron.update(output_current)
  print(f"t={t} " + " ".join(f"{k}={v}" for k, v in log.items()))