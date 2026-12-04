"""Small EX-1 profiles with the original N/T/background and timing semantics.

Only planted schedules change. This is not the large EX-2 generator: its
periods would not be observable in a 256-timestamp sequence.
"""
import numpy as np

PROFILES = ('localized', 'fragmented', 'misaligned', 'dense')
MOTIFS = (([1, 2], [3, 4]), ([5], [6]))


def generate_case(cfg, profile, seed, bounds):
    if profile not in PROFILES:
        raise ValueError(f'Unknown profile: {profile}')
    if cfg['T'] != 256 or cfg['N'] != 6:
        raise ValueError('The prespecified EX-1 schedules require T=256 and N=6')
    if not 1 <= bounds[0] <= bounds[1]:
        raise ValueError('Positive ordered lag bounds are required')
    rng = np.random.default_rng(seed)
    data = [set(np.flatnonzero(rng.random(cfg['N']) < cfg['background_probability']) + 1)
            for _ in range(cfg['T'])]
    background = [sorted(map(int, b)) for b in data]
    shift = int(rng.integers(-2, 3))
    planted = []
    dropped = []

    def plant(left, right, starts, role):
        for index, unshifted in enumerate(starts):
            t = int(unshifted + shift)
            lag = bounds[0] + index % (bounds[1] - bounds[0] + 1)
            u = t + lag if right else None
            event = dict(left=left, right=right, t=t, u=u, role=role)
            # Keep the same observation horizon; never wrap or remove time bins.
            if t < 0 or t >= cfg['T'] or (u is not None and u >= cfg['T']):
                dropped.append(event)
                continue
            data[t].update(left)
            if right:
                data[u].update(right)
            planted.append(event)

    if profile == 'localized':
        for (left, right), start in zip(MOTIFS, (32, 104)):
            plant(left, right, range(start, start + 32, 4), 'localized')
    elif profile == 'fragmented':
        for (left, right), offset in zip(MOTIFS, (8, 40)):
            for cycle in range(4):
                start = offset + 64 * cycle
                plant(left, right, range(start, start + 24, 4), f'burst-{cycle}')
    elif profile == 'misaligned':
        plant([1], [3, 4], range(32, 64, 4), 'first-partial-pattern')
        plant([2], [3, 4], range(104, 136, 4), 'second-partial-pattern')
        plant([1, 2], [], range(176, 208, 4), 'joint-antecedent-only')
        plant([5], [6], range(104, 136, 4), 'localized-control')
    else:
        for (left, right), offset in zip(MOTIFS, (0, 2)):
            plant(left, right, range(offset, cfg['T'], 4), 'whole-series')

    baskets = [sorted(map(int, b)) for b in data]
    return baskets, dict(profile=profile, seed=seed, shift=shift,
                         background=background, planted=planted, dropped=dropped,
                         nonempty_timestamps=sum(bool(b) for b in baskets))
