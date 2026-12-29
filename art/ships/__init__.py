"""Ships as they look from outside: our own and those we meet (content/vessels.yaml says which, and what
is painted on them). hull.py is the kit they are built from, tools/ships.py lights them and writes
them for the game."""
import os
from functools import partial

import yaml

from . import patrol
from .others import HULLS

_FILE = os.path.join(os.path.dirname(__file__), '..', '..', 'content', 'vessels.yaml')
with open(_FILE, encoding='utf8') as f:
    _vessels = yaml.safe_load(f)

SHIPS = {'patrol': patrol.patrol}
for one in _vessels['others']:
    SHIPS[one['id']] = partial(HULLS[one['hull']], one['id'], 'port' in one)
