import argparse

from . import generate, load_config


def main():
    ap = argparse.ArgumentParser(prog="gridsim")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="generate one scenario from a YAML config")
    g.add_argument("config"); g.add_argument("--out", default="out")
    s = sub.add_parser("sweep", help="sweep metered share x seeds for one generator")
    s.add_argument("config"); s.add_argument("--out", default="out")
    s.add_argument("--shares", type=float, nargs="+", default=[0.03, 0.10, 0.20, 0.30])
    s.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    a = ap.parse_args()
    if a.cmd == "generate":
        root, meta = generate(a.config, a.out)
        print(root, f"metered={meta['metered_share_actual']:.2f} tech={meta['true_tech_loss_share']:.3f} "
                    f"nontech={meta['true_nontech_share']:.3f}")
    else:
        base = load_config(a.config)
        for sh in a.shares:
            for sd in a.seeds:
                cfg = dict(base, metered_share=sh, seed=sd,
                           name=f"{base['generator'].lower()}_ms{int(round(sh * 100)):02d}_s{sd}")
                root, meta = generate(cfg, a.out)
                print(root, f"metered={meta['metered_share_actual']:.2f}")


if __name__ == "__main__":
    main()
