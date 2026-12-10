"""Shared settings: reads config.yaml and the optional .env file in the repo root.

Why a separate file: every script needs the same two things (the settings and the
library folder), and keeping them in one place means a renamed folder is a one-line change.
"""
import os
import yaml

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

try:                                    # .env holds machine-specific values (API key, folder path)
    from dotenv import load_dotenv
    load_dotenv(os.path.join(REPO, '.env'))
except ImportError:                     # python-dotenv not installed: environment variables still work
    pass

CFG = yaml.safe_load(open(os.path.join(REPO, 'config.yaml'), encoding='utf-8'))


def library_root():
    """Folder holding the research library. LIBRARY_ROOT in .env wins over config.yaml."""
    return os.path.expanduser(os.environ.get('LIBRARY_ROOT') or CFG['library']['root'])


def source_folder(kind):
    """Full path of one source subfolder, e.g. source_folder('interviews')."""
    return os.path.join(library_root(), CFG['library']['sources'][kind]['folder'])
