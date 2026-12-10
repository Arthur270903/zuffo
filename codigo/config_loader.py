import json
import os
from typing import Any, Dict


class ConfigValidationError(Exception):
    """Exceção lançada quando o arquivo de configuração viola requisitos da prova."""


def carregar_e_validar_config(caminho_json: str = "config_missao.json") -> Dict[str, Any]:
    if not os.path.exists(caminho_json):
        raise FileNotFoundError(f"Arquivo de configuracao nao encontrado: {caminho_json}")

    with open(caminho_json, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    # Validações obrigatórias do Projeto 1 (P01-P05)
    p1 = cfg.get("projeto_1_familiarizacao", {})
    tol = p1.get("tolerancias_aprovadas", {})

    if p1.get("altura_alvo_m", 0) <= 0:
        raise ConfigValidationError("P01: altura_alvo_m deve ser positiva (1.80 m).")
    if p1.get("lado_quadrado_m", 0) <= 0:
        raise ConfigValidationError("P02: lado_quadrado_m deve ser positivo (1.50 m).")
    if p1.get("tempo_permanencia_vertice_s", 0) < 60.0:
        raise ConfigValidationError("P03: tempo_permanencia_vertice_s deve ser >= 60.0 s.")
    if tol.get("posicao_horizontal_xy_m", 0) <= 0 or tol.get("altura_z_m", 0) <= 0:
        raise ConfigValidationError("P05: tolerancias de posicao e altura devem ser positivas.")
    if tol.get("velocidade_max_pairado_ms", 0) <= 0 or tol.get("velocidade_vertical_max_pouso_suave_ms", 0) <= 0:
        raise ConfigValidationError("P05: limites de velocidade pairada e de pouso devem ser positivos.")

    # Validações obrigatórias do Projeto 2 (R01, R04, R06, R07)
    p2 = cfg.get("projeto_2_missao_baloes", {})
    aprox = p2.get("aproximacao_e_permanencia", {})

    d_max = aprox.get("distancia_maxima_m", 1.0)
    if not (0.0 < d_max <= 0.05):
        raise ConfigValidationError(f"R04: distancia_maxima_m ({d_max} m) deve estar no intervalo (0, 0.05] m.")
    if aprox.get("tempo_permanencia_alvo_s", 0) < 60.0:
        raise ConfigValidationError("R04: tempo_permanencia_alvo_s deve ser >= 60.0 s.")

    return cfg