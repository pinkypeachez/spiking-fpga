import numpy as np
import matplotlib.pyplot as plt

from dataclasses import dataclass

@dataclass(frozen=True)
class CONFIG:
    #----------------------------------Simulationsparameter
    DT = 1e-3 #1ms timestep
    SIM_TIME = 50_000 #50s (450s im paper) 
    PATTERN_L = 50 #ms

    #Datensatz Statistik
    R_MAX = 90.0    #"firing rate in [0,90] Hz interval"
    DS_MAX = 360.0  #Hz/s speed of rate change [0, 360]
    S_MAX = 1800.0  # Hz/s clip interval: [-1800, 1800]
    MAX_SILENCE = 50          #nach 50ms Stille wird ein Spike erzwungen
    PATTERN_FRACTION = 0.25   # 1/4 der Bins sollen durch Pattern ersetzt werden
    JITTER_SD = 1.0  #in ms, Standardabweichung, 0 kein Jitter 
    NOISE_RATE = 10.0  #Hz Zusatzrauschen auf allen PRE Neuronen

    #----------------------------------- SNN Parameter
    N_PRE = 2000
    N_PRE_PATTERN =1000 #die Haelfte der PRE Neuronen ist am Pattern beteiligt
    THRESHOLD = 500.0 #wie im Paper
    W_INIT = 0.475
    TAU_MEM = 10 * DT 
    V_RESET = 0.0
    TAU_SYN = 2.5 * DT  #2.5ms

    #Lernen: STDP Parameter
    A_PLUS = 0.03125 #learning ratio
    A_MINUS = 0.85 * A_PLUS #depression ratio
    TAU_PLUS = 16.8 * DT #16.8ms
    TAU_MINUS = 33.7 *DT #33.7ms

    DW_ZERO = 0.5 * (A_PLUS + (-A_MINUS)) #wenn PRE und  POST im selben Zeitschritt spiken
    W_MIN, W_MAX = 0.0, 1.0


def generate_dataset(conf, seed):

    rng = np.random.default_rng(seed)

    # poisson spike trains 
    r = rng.uniform(low=0, high=conf.R_MAX, size=conf.N_PRE)

    s = rng.uniform(-conf.S_MAX, conf.S_MAX, conf.N_PRE)
    silent = np.zeros(conf.N_PRE, dtype=np.int32)
    data = np.zeros((conf.N_PRE, conf.SIM_TIME), dtype=bool)

    for t in range(conf.SIM_TIME):
        spk = (rng.random(conf.N_PRE) < r *conf.DT) | (silent >= conf.MAX_SILENCE)
        data[:, t] = spk
        silent = np.where(spk, 0, silent + 1)
        # 1. modify firing rate: dr = r + s *  DT       
        # 2. clip in [0,90] Hz:  dr = np.clip(dr, 0, R_MAX)
        r = np.clip(r + s*conf.DT, 0, conf.R_MAX) 
        # 1. modify speed of rate change   s = s + ds  
        # 2.clip in [-1800,1800]
        s = np.clip((s +  rng.uniform(-conf.DS_MAX, conf.DS_MAX, size=conf.N_PRE)), -conf.S_MAX, conf.S_MAX)

    #pattern waehlen und einfuegen
    n_bins = conf.SIM_TIME // conf.PATTERN_L
    n_pattern_bins = int(n_bins * conf.PATTERN_FRACTION)
    chosen_bin_with_pattern = int(rng.integers(n_bins)) 
    pattern = data[: conf.N_PRE_PATTERN, chosen_bin_with_pattern * conf.PATTERN_L:(chosen_bin_with_pattern + 1) * conf.PATTERN_L].copy()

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
        if conf.JITTER_SD > 0:
         jit = np.rint(rng.normal(0, conf.JITTER_SD, p_t.size)).astype(int) 
        else: jit= 0
        block = np.zeros_like(pattern)
        block[p_aff, np.clip(p_t + jit, 0, conf.PATTERN_L - 1)] = True
        data[:conf.N_PRE_PATTERN, bin * conf.PATTERN_L:(bin + 1) * conf.PATTERN_L] = block

    # 10 Hz Rauschen
    chunk_size = 1000 #um nicht das ganze Zufallsarray auf einmal zu erzeugen
    for t in range(0, conf.SIM_TIME, chunk_size):
        chunk = data[:, t: (t+chunk_size)]
        #chunk ist ein view >  in place Aenderung an data 
        chunk |= rng.random(chunk.shape) < (conf.NOISE_RATE * conf.DT)


    #Latenz relativ zum Start des patterns 
    pattern_latency = np.full(conf.SIM_TIME, fill_value= -1) #-1 aka ausserhalb des Patterns
    for bin in pattern_bins:
        pattern_latency[bin*conf.PATTERN_L : bin*conf.PATTERN_L + conf.PATTERN_L] = np.arange(conf.PATTERN_L)

    print(f"mean firing rate: {data.mean() / conf.DT:.1f} Hz (Paper 64 Hz)")
    print(f"{len(pattern_bins)} von {n_bins} Bins enthalten das Pattern")
    return data, pattern_latency, pattern_bins

def normalization(decay_mem, decay_syn):
    #Paper: "and K is a multiplicative constant chosen so that the maximum value of the kernel is 1"
    #= Verbindung mit Gewicht 1 soll bei 1 Spike aus dem Ruhezustand einen EPSP Peak von 1 erzeugen (aka Normierung)
    #es macht das Gewicht direkt als EPSP Hoehe lesbar
    v_k, i_k, peak = 0.0, 1.0, 0.0
    for _ in range(100):
        v_k = v_k * decay_mem + i_k
        i_k *= decay_syn
        peak = max(peak, v_k)
    K_EPSP = 1.0 / peak
    return K_EPSP


def run_simulation(conf, data):
    v_mem = 0.0
    i_syn = 0.0
    
    weights = np.full(conf.N_PRE, fill_value=conf.W_INIT)
    decay_mem = np.exp(-conf.DT / conf.TAU_MEM)
    decay_syn = np.exp(-conf.DT / conf.TAU_SYN)
    K_EPSP = normalization(decay_mem, decay_syn)
    scaled_threshold = conf.THRESHOLD / K_EPSP

    pre_last_spike = np.full(conf.N_PRE,  -np.inf)  
    pre_last_last_spike = np.full(conf.N_PRE,  -np.inf)  

    post_last_spike = -np.inf #da M zu 1 Architektur 

    post_times = []

    refractory = False

    for t in range(conf.SIM_TIME):
        pre = data[:, t]

        # LIF: exponentielle Synapse + Leck + akkumulation
        i_syn = i_syn * decay_syn + weights[pre].sum()
        v_mem = v_mem * decay_mem + i_syn

    # -- LTD: hat pre NACH post gefeuert?
        ltd = pre & (pre_last_spike < post_last_spike) #Maske fuer LTD-Kandidaten

        # Hat PRE Neuron in diesem Zeitschritt t gefeuert? Schreibe t in pre_last_spike
        pre_last_spike[pre] = t
        delta = t - post_last_spike
        weights[ltd] -= conf.A_MINUS * np.exp(-delta*conf.DT/conf.TAU_MINUS) #gewichte schwaechen


        if v_mem > scaled_threshold:
         if refractory == False: 
            v_mem = conf.V_RESET
            i_syn = 0.0          # Paper "Such postsynaptic spike events cause all the EPSPs to be flushed" ?????????? alternativ: Refraktaerzeit erhoehen?
            post_times.append(t)

            # --LTP: Welche PREs haben NACH dem letzten feuern des POSTs gefeuert?
            # in anderen Worten, welche "neue" PREs waren noch nicht in LTP beteiligt? 
            ltp_idx = (post_last_spike - pre_last_spike) < 0 #aka LTP Maske
            post_last_spike = t

            # aufteilen: PRE war vor POST (delta_t > 0) / IM SELBEN Schritt (delta_t = 0) -- sonst hat SNN nichts gelernt
            past = ltp_idx & (pre_last_spike < t)
            same = ltp_idx & (pre_last_spike == t)

            weights[past] += conf.A_PLUS * np.exp(-(t - pre_last_spike[past]) *conf.DT/ conf.TAU_PLUS)
            weights[same] += conf.DW_ZERO
            refractory = True
        else:
            # Neuron kann in diesem Zeitschritt nicht spiken, refractory fuer den naechsten Schritt zuruecksetzen
            refractory = False
        np.clip(weights, conf.W_MIN, conf.W_MAX, out=weights)

    return post_times, weights

def hit_rate(conf, post_times,pattern_latency, pattern_bins):
# ---  Auswertung
    post_times = np.array(post_times, dtype=int)
    lat_pattern_start = pattern_latency[post_times]
    print(f"\n {len(post_times)} POST Spikes insgesamt: ")

    BLOCK = 5000 #statistik in 5s bins
    starts = pattern_bins * conf.PATTERN_L
    for t0 in range(0, conf.SIM_TIME, BLOCK):
        idx_mask = (post_times >= t0) & (post_times < t0 + BLOCK)
        in_pat = lat_pattern_start[idx_mask] >= 0 #-1 bedeutet neuron hat "ausserhalb" des Patterns gefeuert
        n_total_pat = np.sum((starts >= t0) & (starts < t0 + BLOCK)) #N patterns in diesem Block (5s)
        n_hit_unique = len(np.unique(post_times[idx_mask][in_pat] // conf.PATTERN_L))#neuron hat mindestend 1 mal im pattern gefeuert

        print(f"{t0 * conf.DT:5.0f}-{(t0 + BLOCK) * conf.DT:3.0f} s: {idx_mask.sum():4d} Spikes, "
            f"Treffer {n_hit_unique}/{n_total_pat} Pattern, Fehlalarme {np.sum(~in_pat)} ")

    print(f"\nGewichte > 0.5: Pattern Neurone {np.sum(weights[:conf.N_PRE_PATTERN] > 0.5)}, "
        f"andere {np.sum(weights[conf.N_PRE_PATTERN:] > 0.5)}")
    return lat_pattern_start

if __name__ == "__main__":

    conf = CONFIG()
    n_runs = 20

    fig, ax = plt.subplots(figsize=(12, 10))
    # run index = seed
    for seed in range(n_runs):
        data, pattern_latency, pattern_bins  = generate_dataset(conf, seed)
        post_times, weights = run_simulation(conf,data)
        stats = hit_rate(conf,post_times, pattern_latency, pattern_bins)

        pt = np.sort(np.array(post_times, dtype=int))
        lat = pattern_latency[pt]
        mask = lat >= 0

        ax.plot(pt[mask] * conf.DT, lat[mask], label=f"run {seed}")

#TODO: Plot ist unglaublich haesslich......
    ax.set_xlabel("time (s)")
    ax.set_ylabel("latency to pattern start (ms)")
    ax.legend()
    plt.show()
    fig.savefig("multiple_runs_lat.png")
