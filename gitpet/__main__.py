"""Permite rodar o GitPet com ``python -m gitpet``."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
