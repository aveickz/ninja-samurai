"""Печать персонажей с собственной рубашкой. Параметры — см. --help."""
from pathlib import Path
import runpy


if __name__ == '__main__':
    builder = runpy.run_path(str(Path(__file__).with_name('build-print-sheets.py')))
    builder['main']('chars')
