"""Shared HTTP retry handling for provider adapters."""

import time

import requests


def post_json_with_retry(url, headers, payload, max_retries=3, timeout=120):
    for intento in range(1, max_retries + 1):
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=timeout)
        except requests.RequestException as error:
            if intento == max_retries:
                raise RuntimeError(f"Error de conexión con la API: {error}") from error
            time.sleep(min(2 ** intento, 10))
            continue

        if response.status_code == 429 or response.status_code >= 500:
            if intento < max_retries:
                tiempo_espera = 30 * intento if response.status_code == 429 else 5 * intento
                time.sleep(tiempo_espera)
                continue

        if not response.ok:
            try:
                detalle = response.json()
            except ValueError:
                detalle = response.text[:500]
            raise RuntimeError(f"Error HTTP {response.status_code}: {detalle}")

        return response.json()

    raise RuntimeError("No se pudo completar la llamada a la API.")
