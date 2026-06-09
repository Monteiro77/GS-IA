"""
01_download_data.py
====================
Baixa o catalogo cumulativo de Kepler Objects of Interest (KOI) diretamente
do NASA Exoplanet Archive via servico TAP (Table Access Protocol).

O resultado e salvo em data/koi_cumulative.csv.

Fonte: https://exoplanetarchive.ipac.caltech.edu/
Tabela: cumulative (Kepler Objects of Interest)

Uso:
    python src/01_download_data.py
"""

import ssl
import urllib.parse
import urllib.request
from pathlib import Path

# Diretorio raiz do projeto (pasta acima de src/)
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)
OUT_CSV = DATA_DIR / "koi_cumulative.csv"

# Colunas que vamos solicitar. Inclui o alvo (koi_disposition), variaveis
# observacionais do transito/planeta, propriedades da estrela hospedeira e
# tambem as flags de falso-positivo (usadas APENAS para discussao de leakage).
COLUMNS = [
    "kepoi_name", "kepler_name", "koi_disposition", "koi_pdisposition",
    "koi_score",
    # flags de falso positivo (NAO usar como feature - vazamento de rotulo)
    "koi_fpflag_nt", "koi_fpflag_ss", "koi_fpflag_co", "koi_fpflag_ec",
    # caracteristicas do transito / planeta
    "koi_period", "koi_duration", "koi_depth", "koi_prad", "koi_teq",
    "koi_insol", "koi_model_snr", "koi_impact", "koi_num_transits",
    "koi_count", "koi_tce_plnt_num",
    # propriedades da estrela hospedeira
    "koi_steff", "koi_slogg", "koi_srad", "koi_kepmag",
]

QUERY = "select " + ",".join(COLUMNS) + " from cumulative"
URL = (
    "https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query="
    + urllib.parse.quote(QUERY)
    + "&format=csv"
)


def main() -> None:
    print("Baixando catalogo KOI do NASA Exoplanet Archive...")
    print("Query:", QUERY)

    # Alguns ambientes Windows tem problemas de verificacao de certificado;
    # criamos um contexto tolerante apenas para este download publico.
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    with urllib.request.urlopen(URL, timeout=120, context=ctx) as resp:
        data = resp.read()

    OUT_CSV.write_bytes(data)
    n_linhas = data.decode("utf-8", "ignore").count("\n")
    print(f"Salvo em: {OUT_CSV}")
    print(f"Tamanho: {len(data)/1024:.1f} KB | ~{n_linhas-1} registros")


if __name__ == "__main__":
    main()
