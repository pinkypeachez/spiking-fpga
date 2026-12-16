import numpy as np
import math 

from common.configs import DatasetConf, SNNConf
from common.dataset_generation import generate_dataset
from float_implementation.snn_dynamics import normalization
from fixpoint_implementation.fpga_validation import LIF, sat_limits

"""Constraints & Beobachtungen:
 1. Threshold muss mit demselben Skalierungsfaktor wie Gewicht skaliert werden
 2. ...und Threshold bestimmt die Bitbreite von Vmem! 
 3. I_FRAC darf nicht kleiner sein als W_FRAC, sonst verliere ich Praezision
 4. Current muss ausreichend integer Stellen haben I_W - I_FRAC, damit es die Gewichte akkumulieren kann ohne direkt zu ueberlaufen"""

def next_bitwidth(number, signed):
    #Laut Doku: "Returns the number of bits necessary to represent an integer in binary, EXCLUDING the sign and leading zeros"
    bw = int(number).bit_length()
    if signed: 
        return bw+1 #mit vorzeichen
    else: return bw

# SIMULATION
data_conf = DatasetConf()
snn_conf = SNNConf()

#Simulationszeit ueberschreiben um laengeren Datensatz mit demselben Pattern (seed)zu generieren
# sodass Lernen auf "ungesehenen" Daten getestet werden kann
object.__setattr__(data_conf, "SIM_TIME",80_000) 


weights_float = np.load("weights_float_0.npy")
print(f" Weights shape: {weights_float.shape}")
data, pattern_latency, pattern_bins = generate_dataset(data_conf, 0)
K_EPSP = normalization(np.exp(-data_conf.DT / snn_conf.TAU_MEM),
                       np.exp(-data_conf.DT / snn_conf.TAU_SYN))

# Suchraum definieren (bw steht fuer bitwidth)
w_bw_max = 8
W_SIGNED = True
V_SIGNED, I_SIGNED = True, True

results = []

detailed_output = False #ich will nur wissen ob Neuron gespiked hat

for W_W in range(2 if W_SIGNED else 1, w_bw_max+1):
    print(f"Weight bitwidth {W_W}: different combinations are being tested...")

    # Gewichte auf die W_W Bitbreite skalieren:
    W_MIN, W_MAX = sat_limits(W_W, W_SIGNED)
    scale_factor = W_MAX / snn_conf.W_MAX #von [0, 1] auf [0, W_MAX] skalieren (da hier nur signed gewichte) 
    
    weights = np.rint(weights_float * scale_factor).astype(np.int64)
    currents = np.einsum("i,it->t", weights, data)   # inference mode: einmal pro Bitbreite currents berechnen (um die Scheife zu sparen)

    v_th_normalized = (snn_conf.THRESHOLD / K_EPSP)
    v_th_scaled  = math.ceil(v_th_normalized * scale_factor)

    v_w_constraint  = next_bitwidth(v_th_scaled, V_SIGNED)
    i_w_at_least = v_w_constraint    #WENN die Annahme gemacht wird, dass V_W = I_W ist

    for W_FRAC in range(W_W):
        for v_frac_bw in range(W_FRAC,i_w_at_least):
            I_FRAC,V_FRAC = v_frac_bw,v_frac_bw     #WENN die Annahme gemacht wird, dass V_W = I_W ist:
            FORMAT_SHIFT = I_FRAC - W_FRAC # betrifft Synapse

            V_TH_SHIFTED = v_th_scaled << FORMAT_SHIFT # betrifft LIF
            V_W = I_W = next_bitwidth(V_TH_SHIFTED, V_SIGNED)
            I_MIN, I_MAX = sat_limits(I_W, I_SIGNED)

            neuron = LIF(V_W, V_SIGNED, I_W, I_SIGNED, V_TH_SHIFTED)
            hits = set()
            false_alarms = 0
            for t, current in enumerate(np.minimum(currents << FORMAT_SHIFT, I_MAX)): #saettigung (da gewichte nur in [0,1] liegen, nur positive Saettigung)
                if neuron.update(int(current),  I_MIN, I_MAX, detailed_output):
                    if pattern_latency[t] >= 0:
                        hits.add(t // data_conf.PATTERN_L)
                    else:
                        false_alarms += 1

            results.append((len(hits), false_alarms, W_W, W_FRAC, V_W, V_FRAC, V_TH_SHIFTED))

results.sort(key=lambda r: (-r[0], r[1]))

print("Hits           Fails      W_W  W_FRAC  V_W  V_FRAC  V_TH_RAW")
for hits, alarms, w_w, w_frac, v_w, v_frac, th in results:
    print(f"{hits}/{len(pattern_bins)}  {alarms:10}  {w_w:3}  {w_frac:6}  {v_w:3}  {v_frac:6}  {th:8}")
