"""Resource-limited generation; incomplete TSVs never become experiment inputs."""
import json
from pathlib import Path
import sys
from experiments.thesis import generate
from experiments.thesis.runtime import digest, write_json


def main():
    job = json.loads(Path(sys.argv[1]).read_text())
    path = Path(job['path'])
    temporary = path.with_suffix('.incomplete')
    recipe = getattr(generate, job['generator'])(temporary, *job['args'], **job['kwargs'])
    temporary.replace(path)
    generate.save_recipe(path, recipe)
    manifest = dict(path=str(path), sha256=digest(path), recipe=recipe)
    write_json(path.with_suffix('.manifest.json'), manifest)
    print(json.dumps(manifest))


if __name__ == '__main__':
    main()
