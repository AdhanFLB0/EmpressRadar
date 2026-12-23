"""Inicialização do EmpressRadar V2.0."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PY_DIR = ROOT_DIR / "py"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(PY_DIR) not in sys.path:
    sys.path.insert(0, str(PY_DIR))

from BackEndLocal.Servidor import criar_app  # noqa: E402


def main():
    app = criar_app()
    print("=" * 60)
    print("                  EMPRESS RADAR")
    print("                BUSINESS SUITE V2.0")
    print("=" * 60)
    print("Dashboard: http://127.0.0.1:5000")
    print("API local: http://127.0.0.1:5000/api/health")
    print("Ctrl+C para encerrar. O servidor aceita apenas conexões locais.")
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False, threaded=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[EMPRESS RADAR] Servidor encerrado.")
