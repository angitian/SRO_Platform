from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROUTER_PATH = BASE_DIR / "router.py"
OUTPUT_DIR = BASE_DIR

with open(ROUTER_PATH, "r", encoding="utf-8") as f:
    code = f.read()

# Let's extract the imports from router.py first.
# We will use regex to find all import blocks at the top.
imports_match = re.match(r"^(?:(?!@router\.).)*", code, re.DOTALL)
imports_block = imports_match.group(0) if imports_match else ""

# Ensure we import APIRouter and dependencies
header = imports_block.strip() + "\n\nrouter = APIRouter()\n\n"

print("Header imports block length:", len(header))
