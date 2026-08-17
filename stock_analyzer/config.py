"""Umbrales y configuración, tomados de stock-analyzer-SKILL.md."""
from __future__ import annotations

import os
from pathlib import Path


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")


_load_dotenv()

# --- Dividendos — sección 'Análisis de Dividendos — 5 Ángulos' ---
PAYOUT_RATIO_COMODO = 0.60
PAYOUT_RATIO_VIGILAR = 0.80
FCF_PAYOUT_SANO = 0.70

DIVIDEND_KING_ANIOS = 50
DIVIDEND_ARISTOCRAT_ANIOS = 25

# --- Red flags — sección 'Señales de Alerta' ---
DE_RATIO_INDUSTRIALES_MAX = 3.0
INTEREST_COVERAGE_MIN = 3.0

# --- Opciones — referencia para módulos futuros (fuera de alcance v1) ---
COVERED_CALL_DELTA_MIN = 0.20
COVERED_CALL_DELTA_MAX = 0.35
COVERED_CALL_DTE_MIN = 30
COVERED_CALL_DTE_MAX = 45

# --- Fuentes de datos ---
ALPHA_VANTAGE_API_KEY = os.environ.get("ALPHA_VANTAGE_API_KEY")
