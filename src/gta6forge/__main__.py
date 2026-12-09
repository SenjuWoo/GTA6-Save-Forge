import sys

# --version answers before the CLI (and its imports) load
if sys.argv[1:2] == ['--version']:
    from gta6forge import __version__
    print(__version__)
    sys.exit(0)

from gta6forge.cli import main

sys.exit(main())
