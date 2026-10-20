import os

import yaml


def load_credentials(path: str) -> dict:
    expanded = os.path.expanduser(path)
    with open(expanded) as f:
        return yaml.safe_load(f)
