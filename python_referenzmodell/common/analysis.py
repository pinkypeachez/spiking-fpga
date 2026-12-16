import numpy as np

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

    return lat_pattern_start