"""Permite rodar o CommitPet com ``python -m commitpet``."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
