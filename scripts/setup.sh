#!/bin/bash
# ================================================================
# CCTV Predictive Sentinel — Setup Script (Mac/Linux)
# ================================================================
set -e

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'

echo -e "${GREEN}"
echo "  ╔══════════════════════════════════════════════╗"
echo "  ║    CCTV PREDICTIVE SENTINEL — SETUP          ║"
echo "  ║    DENSO Smart Safe Hackathon 2026           ║"
echo "  ╚══════════════════════════════════════════════╝"
echo -e "${NC}"

# ── Python check ──────────────────────────────────────────────
echo -e "${YELLOW}[1/5] Checking Python...${NC}"
if ! command -v python3 &>/dev/null; then
	echo -e "${RED}❌ Python3 not found. Install Python 3.11+${NC}"; exit 1
fi
PY=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo -e "${GREEN}✅ Python ${PY}${NC}"

# ── venv ──────────────────────────────────────────────────────
echo -e "${YELLOW}[2/5] Creating virtual environment...${NC}"
if [ ! -d "venv" ]; then
	python3 -m venv venv
	echo -e "${GREEN}✅ venv created${NC}"
else
	echo -e "${GREEN}✅ venv already exists${NC}"
fi
source venv/bin/activate

# ── pip upgrade ───────────────────────────────────────────────
echo -e "${YELLOW}[3/5] Upgrading pip...${NC}"
pip install --upgrade pip -q
echo -e "${GREEN}✅ pip upgraded${NC}"

# ── install deps ──────────────────────────────────────────────
echo -e "${YELLOW}[4/5] Installing dependencies...${NC}"
pip install -r requirements.txt
echo -e "${GREEN}✅ Dependencies installed${NC}"

# ── create runtime dirs ───────────────────────────────────────
echo -e "${YELLOW}[5/5] Creating runtime directories...${NC}"
mkdir -p data logs screenshots
touch data/.gitkeep logs/.gitkeep screenshots/.gitkeep
echo -e "${GREEN}✅ Directories ready${NC}"

echo -e "${GREEN}"
echo "  ╔══════════════════════════════════════════════╗"
echo "  ║          ✅  SETUP COMPLETE!                 ║"
echo "  ╠══════════════════════════════════════════════╣"
echo "  ║  Activate:                                   ║"
echo "  ║    source venv/bin/activate                  ║"
echo "  ║                                              ║"
echo "  ║  Run pipeline:                               ║"
echo "  ║    python main.py --demo    (mock, no GPU)   ║"
echo "  ║    python main.py           (webcam)         ║"
echo "  ║                                              ║"
echo "  ║  Run dashboard:                              ║"
echo "  ║    streamlit run src/dashboard/app.py        ║"
echo "  ║    → http://localhost:8501                   ║"
echo "  ║                                              ║"
echo "  ║  Run tests:                                  ║"
echo "  ║    pytest tests/ -v                          ║"
echo "  ╚══════════════════════════════════════════════╝"
echo -e "${NC}"