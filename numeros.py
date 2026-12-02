"""Presentación española independiente del locale de Python."""
import math

def numero_es(value, decimals=2):
    value=float(value)
    if not math.isfinite(value):raise ValueError('Número no finito.')
    if round(value,decimals)==0:value=0.
    return f'{value:,.{decimals}f}'.translate(str.maketrans({',':'.','.':','}))
