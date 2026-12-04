import numpy as np
import matplotlib.pyplot as plt

seed =0
rng = np.random.default_rng(seed)

#------------------------------------------ Simulation (Parameter kommen aus dem Paper, Seite 8 Abschnitt "Poisson spike trains")
DT = 1e-3 #1ms timestep
SIM_TIME = 50_000 #50s (450s im paper) 
PATTERN_L = 50 #ms

#Netzarchitektur (N_PRE zu 1) - N_PRE wird hier synonym zu Input Neuronen verwendet
N_PRE = 2000
N_PRE_PATTERN =1000 #die Haelfte der PRE Neuronen ist am Pattern beteiligt!!

#Datensatz Statistik
# "firing rate in [0,90] Hz interval"
R_MAX = 90.0    #obere Schranke

DS_MAX = 360.0  #Hz/s speed of rate change [0, 360]
S_MAX = 1800.0  # Hz/s clip interval: [-1800, 1800]

MAX_SILENCE = 50          #nach 50ms Stille wird ein Spike erzwungen
PATTERN_FRACTION = 0.25   # 1/4 der Bins sollen durch Pattern ersetzt werden
JITTER_SD = 1.0  #in ms, Standardabweichung, 0 kein Jitter 
NOISE_RATE = 10.0  #Hz Zusatzrauschen auf allen PRE Neuronen

# poisson spike trains 
r = rng.uniform(low=0, high=R_MAX, size=N_PRE)
s = rng.uniform(-S_MAX, S_MAX, N_PRE)
silent = np.zeros(N_PRE, dtype=np.int32)
data = np.zeros((N_PRE, SIM_TIME), dtype=bool)

for t in range(SIM_TIME):
    spk = (rng.random(N_PRE) < r *DT) | (silent >= MAX_SILENCE)
    data[:, t] = spk
    silent = np.where(spk, 0, silent + 1)
    # 1. modify firing rate: dr = r + s *  DT       
    # 2. clip in [0,90] Hz:  dr = np.clip(dr, 0, R_MAX)
    r = np.clip(r + s*DT, 0, R_MAX) 
    # 1. modify speed of rate change   s = s + ds  
    # 2.clip in [-1800,1800]
    s = np.clip((s +  rng.uniform(-DS_MAX, DS_MAX, size=N_PRE)), -S_MAX, S_MAX)

#pattern waehlen und einfuegen
n_bins = SIM_TIME // PATTERN_L
n_pattern_bins = int(n_bins * PATTERN_FRACTION)
chosen_bin_with_pattern = 10 #FIX2: siehe Erklaerung in diary.md unter "FIX2"
pattern = data[: N_PRE_PATTERN, chosen_bin_with_pattern * PATTERN_L:(chosen_bin_with_pattern + 1) * PATTERN_L].copy()

chosen = {chosen_bin_with_pattern}

# zufaellige n_pattern_bins aus n_bins durch Pattern ersetzen
for bin in rng.permutation(n_bins):
    if len(chosen) >= n_pattern_bins:
        break
    bin = int(bin)
    if bin not in chosen and bin - 1 not in chosen and bin + 1 not in chosen:
        chosen.add(bin)
pattern_bins = np.array(sorted(chosen))

#jitter hinfuegen
p_aff, p_t = np.nonzero(pattern)
for bin in pattern_bins:
    if JITTER_SD > 0:
     jit = np.rint(rng.normal(0, JITTER_SD, p_t.size)).astype(int) 
    else: jit= 0
    block = np.zeros_like(pattern)
    block[p_aff, np.clip(p_t + jit, 0, PATTERN_L - 1)] = True
    data[:N_PRE_PATTERN, bin * PATTERN_L:(bin + 1) * PATTERN_L] = block

# 10 Hz Rauschen
chunk_size = 1000 #um nicht das ganze Zufallsarray auf einmal zu erzeugen
for t in range(0, SIM_TIME, chunk_size):
    chunk = data[:, t: (t+chunk_size)]
    #chunk ist ein view >  in place Aenderung an data 
    chunk |= rng.random(chunk.shape) < (NOISE_RATE * DT)


#Latenz relativ zum Start des patterns 
pattern_latency = np.full(SIM_TIME, fill_value= -1) #-1 aka ausserhalb des Patterns
for bin in pattern_bins:
    pattern_latency[bin*PATTERN_L : bin*PATTERN_L + PATTERN_L] = np.arange(PATTERN_L)

print(f"mean firing rate: {data.mean() / DT:.1f} Hz (Paper 64 Hz)")
print(f"{len(pattern_bins)} von {n_bins} Bins enthalten das Pattern")


# -------------------- LIF Neuron + Synapse + STDP Parameter 
# FEHLER FIX: davor war simulationsschritt DT in ms aber alle Taus waren in sekunden angegeben!!!!!!!!!!!!! 

#Leaky Integrate and Fire
v_mem = 0.0
TAU_MEM = 10 * DT # Umwandlung in Sekunden!!! 10ms = 0.010
V_RESET = 0.0
decay_mem = np.exp(-DT / TAU_MEM)

# Synapse
i_syn = 0.0
TAU_SYN = 2.5 * DT  #2.5ms
decay_syn = np.exp(-DT / TAU_SYN)

W_INIT = 0.475
weights = np.full(N_PRE, fill_value=W_INIT)

#Paper: "and K is a multiplicative constant chosen so that the maximum value of the kernel is 1"
#= Verbindung mit Gewicht 1 soll bei 1 Spike aus dem Ruhezustand einen EPSP Peak von 1 erzeugen (aka Normierung)
#es macht das Gewicht direkt als EPSP Hoehe lesbar
v_k, i_k, peak = 0.0, 1.0, 0.0
for _ in range(100):
    v_k = v_k * decay_mem + i_k
    i_k *= decay_syn
    peak = max(peak, v_k)
K_EPSP = 1.0 / peak

threshold = 500.0 #wie im Paper
scaled_threshold = threshold / K_EPSP

#Lernen: STDP Parameter
A_PLUS = 0.03125 #learning ratio
A_MINUS = 0.85 * A_PLUS #depression ratio
TAU_PLUS = 16.8 * DT #16.8ms
TAU_MINUS = 33.7 *DT #33.7ms

DW_ZERO = 0.5 * (A_PLUS + (-A_MINUS)) #FIX!!!!!!! fuer den Fall wenn PRE und  POST im selben Zeitschritt spiken
W_MIN, W_MAX = 0.0, 1.0

pre_last_spike = np.full(N_PRE,  -np.inf)  
pre_last_last_spike = np.full(N_PRE,  -np.inf)  

post_last_spike = -np.inf #da M zu 1 Architektur 

post_times = []

log_time, log_mean_pat_w, log_mean_other_w = [], [], []

refractory = False

for t in range(SIM_TIME):
    pre = data[:, t]

    # LIF: exponentielle Synapse + Leck + akkumulation
    #i_syn = i_syn * decay_syn + K_EPSP * weights[pre].sum() #als Alternative zum Skalieren des thresholds
    i_syn = i_syn * decay_syn + weights[pre].sum()
    v_mem = v_mem * decay_mem + i_syn

   # -- LTD: hat pre NACH post gefeuert?
    ltd = pre & (pre_last_spike < post_last_spike) #Maske fuer LTD-Kandidaten

    # Hat PRE Neuron in diesem Zeitschritt t gefeuert? Schreibe t in pre_last_spike
    pre_last_spike[pre] = t
    delta = t - post_last_spike
    weights[ltd] -= A_MINUS * np.exp(-delta*DT/TAU_MINUS) #gewichte schwaechen


    if v_mem > scaled_threshold:
      if refractory == False: 
        v_mem = V_RESET
        i_syn = 0.0          # Paper "Such postsynaptic spike events cause all the EPSPs to be flushed" ?????????? alternativ: Refraktaerzeit erhoehen?
        post_times.append(t)

        # --LTP: Welche PREs haben NACH dem letzten feuern des POSTs gefeuert?
        # in anderen Worten, welche "neue" PREs waren noch nicht in LTP beteiligt? 
        ltp_idx = (post_last_spike - pre_last_spike) < 0 #aka LTP Maske
        post_last_spike = t

          # aufteilen: PRE war vor POST (delta_t > 0) / IM SELBEN Schritt (delta_t = 0) -- sonst hat SNN nichts gelernt
        past = ltp_idx & (pre_last_spike < t)
        same = ltp_idx & (pre_last_spike == t)

        weights[past] += A_PLUS * np.exp(-(t - pre_last_spike[past]) *DT/ TAU_PLUS)
        weights[same] += DW_ZERO
        refractory = True
      else:
         # Neuron kann in diesem Zeitschritt nicht spiken, refractory fuer den naechsten Schritt zuruecksetzen
         refractory = False


    np.clip(weights, W_MIN, W_MAX, out=weights)


    if t % 1000 == 0:
        log_time.append(t * DT)
        log_mean_pat_w.append(weights[:N_PRE_PATTERN].mean()) #da die ersten N_PRE_PATTERN (1000 Neuronen) am Pattern beteiligt sind
        log_mean_other_w.append(weights[N_PRE_PATTERN:].mean())

# ---  Auswertung
post_times = np.array(post_times, dtype=int)
lat_pattern_start = pattern_latency[post_times]
print(f"\n {len(post_times)} POST Spikes insgesamt: ")

BLOCK = 5000 #statistik in 5s bins
starts = pattern_bins * PATTERN_L
for t0 in range(0, SIM_TIME, BLOCK):
    idx_mask = (post_times >= t0) & (post_times < t0 + BLOCK)
    in_pat = lat_pattern_start[idx_mask] >= 0 #-1 bedeutet neuron hat "ausserhalb" des Patterns gefeuert
    n_total_pat = np.sum((starts >= t0) & (starts < t0 + BLOCK)) #N patterns in diesem Block (5s)
    n_hit_unique = len(np.unique(post_times[idx_mask][in_pat] // PATTERN_L))#neuron hat mindestend 1 mal im pattern gefeuert

    print(f"{t0 * DT:5.0f}-{(t0 + BLOCK) * DT:3.0f} s: {idx_mask.sum():4d} Spikes, "
          f"Treffer {n_hit_unique}/{n_total_pat} Pattern, Fehlalarme {np.sum(~in_pat)} ")

print(f"\nGewichte > 0.5: Pattern Neurone {np.sum(weights[:N_PRE_PATTERN] > 0.5)}, "
      f"andere {np.sum(weights[N_PRE_PATTERN:] > 0.5)}")

print(weights)

fig, axs = plt.subplots(3, 1, figsize=(12, 10))
axs[0].scatter(post_times[lat_pattern_start >= 0] * DT, lat_pattern_start[lat_pattern_start >= 0],s=4, label="in pattern")
axs[0].scatter(post_times[lat_pattern_start < 0] * DT, np.full(np.sum(lat_pattern_start < 0), -3), s=4, c="r", label="out of pattern")
axs[0].set_xlabel("time (s)")
axs[0].set_ylabel("latency to pattern start (ms)")
axs[0].legend()

axs[1].plot(log_time, log_mean_pat_w, label="pattern afferents")
axs[1].plot(log_time, log_mean_other_w, c="gray", label="others")
axs[1].set_xlabel("time (s)")
axs[1].set_ylabel("mean weight")
axs[1].legend()

#axs[2].plot(weights, ".", markersize=2)
idx = np.arange(len(weights))
axs[2].plot(idx[:N_PRE_PATTERN], weights[:N_PRE_PATTERN], ".", markersize=2)
axs[2].plot(idx[N_PRE_PATTERN:], weights[N_PRE_PATTERN:], ".", c="gray", markersize=2)
axs[2].axvline(N_PRE_PATTERN, color="k", linestyle="--")#dashed Trennlinie zwischen den Neuronen die im Pattern beteiligt und nicht beteiligt sind
axs[2].set_xlabel("afferents")
axs[2].set_ylabel("final weights")
plt.tight_layout()
plt.show()
fig.savefig("masquelier2008-results.png")

#gewichte freezen 
np.save(f"weights_float_{seed}.npy", weights)