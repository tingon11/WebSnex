#!/usr/bin/env python3
"""Avvio dell'interfaccia grafica:  python gui.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from websnex.gui import main  # noqa: E402
except ImportError as e:
    sys.exit(f"Manca una dipendenza ({e.name}). Installa con:  pip install -r requirements.txt")

raise SystemExit(main())
