"""Where the art pipeline reads and writes."""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CONTENT = os.path.join(ROOT, 'content')
# Finished files the game loads.
PUBLIC = os.path.join(ROOT, 'public', 'assets')
# Intermediate files: never committed.
WORK = os.environ.get('ART_WORK', os.path.join(ROOT, 'artifacts', 'art'))
# Built tools (the light baker).
BIN = os.environ.get('ART_BIN', '/home/user/art-env/bin')
