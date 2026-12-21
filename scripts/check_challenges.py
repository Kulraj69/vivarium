"""Regenerate or verify the two export-contract episodes on the published challenge."""
import argparse
import json
from pathlib import Path
from vivarium_core.rehoboam import RehoboamConfig
from vivarium_core.watch import watch

EXAMPLES = Path(__file__).resolve().parents[1] / 'rehoboam_examples'
CASES = {
    'trade': dict(seed=19, population=32, districts=4, population_cap=102,
                  shock_pct=82, shock_start=10, support_budget=760),
    'dry': dict(seed=9, population=24, districts=3, population_cap=85,
                shock_pct=90, support_budget=360),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true', help='replace the saved contract trials')
    args = parser.parse_args()
    base = json.loads((EXAMPLES/'scenario.json').read_text())
    for name, changes in CASES.items():
        config = RehoboamConfig(**{**base, **changes})
        result = watch(config, keep_exports=True)
        target = EXAMPLES / f'challenge-{name}.json'
        if args.write:
            target.write_text(json.dumps(result, separators=(',', ':')) + '\n')
        if json.loads(target.read_text()) != result:
            raise SystemExit(f'{name} no longer matches')
        print(name, result['scans'][-1]['decision'], flush=True)


if __name__ == '__main__':
    main()
