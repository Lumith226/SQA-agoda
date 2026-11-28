"""Current report entry point; native results are authoritative."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from revise_final import build
if __name__ == "__main__":
    build()
