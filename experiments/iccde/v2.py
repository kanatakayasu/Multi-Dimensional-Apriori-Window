"""Antecedent-window-v2 EX-2/3: internal ablation and synthetic scaling only."""
import argparse
import json
from pathlib import Path

from experiments.taimma.runner import ROOT, key, run


def conditions(cfg, pilot=False):
    rows = []
    base = cfg['base']

    def add(stage, values, profile, variant, ordinary='full', axes=None, planted_lag=None):
        source = dict(T=values['T'], N=values['N'], profile=profile)
        if planted_lag is not None:
            source['planted_lag'] = planted_lag
        params = dict(window_span=values['W'], threshold=values['theta'],
                      min_lag=values['min_lag'], max_lag=values['max_lag'], max_length=None)
        ident = key(dict(source=source, params=params, variant=variant, ordinary=ordinary))
        rows.append(dict(id=f'{stage.lower()}-{ident}', stage=stage, source=source,
                         params=params, variant=variant, ordinary_variant=ordinary, axes=axes or []))

    for profile in cfg['ex2']['profiles']:
        setting = base | {'T': cfg['ex2']['T']}
        for variant in cfg['ex2']['variants']:
            add('EX-2', setting, profile, variant)
        for ordinary in cfg['ex2']['ordinary_variants']:
            add('EX-2', setting, profile, 'full', ordinary)

    unique = {}
    for axis, values in cfg['ex3']['axes'].items():
        for value in values:
            setting = (base | dict(min_lag=value[0], max_lag=value[1]) if axis.startswith('lag_')
                       else base | {axis: value})
            profiles = cfg['ex3']['scale_profiles'] if axis in ('T', 'N') else ['localized']
            for profile in profiles:
                code = key(dict(setting=setting, profile=profile))
                if code not in unique:
                    unique[code] = [setting, profile, []]
                unique[code][2].append(dict(axis=axis, value=value))
    for setting, profile, axes in unique.values():
        for variant in cfg['ex3']['variants']:
            add('EX-3', setting, profile, variant, axes=axes)
    lag = cfg['ex3'].get('diagnostic_planted_lag')
    if lag is not None:
        for variant in cfg['ex3']['variants']:
            add('EX-3', base | dict(min_lag=lag[0], max_lag=lag[1]), 'localized', variant,
                axes=[dict(axis='planted_long_lag', value=lag)], planted_lag=lag)
    if pilot:
        # All ablations and the extremes of every sensitivity, separate seed.
        rows = [r for r in rows if r['stage'] == 'EX-2' or any(
            a['axis'] == 'planted_long_lag' or
            a['value'] in (cfg['ex3']['axes'][a['axis']][0], cfg['ex3']['axes'][a['axis']][-1])
            for a in r['axes'])]
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=ROOT / 'experiments/configs/iccde2027_v2_ex23.json')
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--pilot', action='store_true')
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    cfg = json.loads(args.config.read_text())
    if cfg['support_semantics'] != 'antecedent-window-v2':
        raise ValueError('this runner requires antecedent-window-v2')
    run(cfg, args.run_id, args.pilot, args.resume, condition_rows=conditions(cfg, args.pilot),
        build_root='runs/iccde-v2-build', run_prefix='iccde-', ablation_key='ex2', strict=True,
        extra_sources=[args.config.resolve(), Path(__file__).resolve()])


if __name__ == '__main__':
    main()
