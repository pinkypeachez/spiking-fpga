import argparse
import sys

import numpy as np
from pathlib import Path

from common.configs import DatasetConf, SNNConf
from common.dataset_generation import generate_dataset
from common.analysis import hit_rate
from float_implementation.snn_dynamics import run_simulation


def parse_args():
    p = argparse.ArgumentParser(description="Masquelier 2008: inference only / STDP learning")
    p.add_argument("-m", "--mode", choices=["stdp", "inference"], default="stdp",
                   help="stdp: STDP learning, inference: input frozen weights with -i flag (default: stdp)")
    p.add_argument("-i", "--input", default=None,
                   help="Weight file (.npy). You cant start inference mode without a weight file!")
    p.add_argument("-s", "--seed", type=int, default=0,
                   help="You can specify a seed for dataset generation. Ignored in inference mode! In inference mode it is parsed from the weight file name")
    args = p.parse_args()

    if args.mode == "inference":
        if args.input is None:
         p.error("You cant start inference mode without a weight file! \n"
         "USAGE: --mode inference --weights <weights.npy>")
        else: # seed aus dem dateinamen extrahieren & als seed setzen
         args.seed = int(Path(args.input).stem.split("_")[-1])

    return args

def main():
    args = parse_args()
    print(f"Starting script with: {args}")
    learn = args.mode == "stdp"

    data_conf = DatasetConf()
    snn_conf = SNNConf()
    #print(f"Data Config: {data_conf} \n \n SNN Config: {snn_conf}\n")

    # Gewichte laden / init
    if args.input is not None:
        weights = np.load(args.input)
        if weights.shape != (data_conf.N_PRE,):
            sys.exit(f"Weights have {weights.shape} shape, expected shape: ({data_conf.N_PRE, data_conf.N_POST})")
    else:
        weights = np.full(data_conf.N_PRE, fill_value=snn_conf.W_INIT)

    data, pattern_latency, pattern_bins  = generate_dataset(data_conf, args.seed)
    post_times, weights = run_simulation(snn_conf, data_conf, data, weights, learn) # stdp/ inference mode
    stats = hit_rate(data_conf,post_times, pattern_latency, pattern_bins)

    pt = np.sort(np.array(post_times, dtype=int))
    lat = pattern_latency[pt]
    mask = lat >= 0

    #gewichte freezen 
    if args.mode == "stdp":
        filename= f"weights_float_{args.seed}.npy"
        np.save(filename, weights)
        print(f"Weights have been saved to '{filename}'")

    
    print(f"\n Weight stats: \n"
          f" Weights > 0.5:{np.sum(weights[:data_conf.N_PRE_PATTERN] > 0.5)} pattern neurons, "
        f"{np.sum(weights[data_conf.N_PRE_PATTERN:] > 0.5)} others ")
    
if __name__ == "__main__":
    main()
