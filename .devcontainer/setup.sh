#!/usr/bin/env bash
# One-time setup: Python packages, Ollama, the two open-source models and four sample PDFs.
set -e
cd "$(dirname "$0")/.."
pip install --quiet -r requirements.txt
sudo apt-get update -qq && sudo apt-get install -y -qq zstd >/dev/null
curl -fsSL https://ollama.com/install.sh | sh
(ollama serve > /tmp/ollama.log 2>&1 &) ; sleep 5
ollama pull llama3.2
ollama pull nomic-embed-text
# Sample PDFs: US government (NIST) publications, public domain.
N=https://nvlpubs.nist.gov/nistpubs
curl -fsSL -o NIST.SP.800-207.pdf $N/SpecialPublications/NIST.SP.800-207.pdf || true
curl -fsSL -o NIST.CSWP.29.pdf $N/CSWP/NIST.CSWP.29.pdf || true
curl -fsSL -o NIST.AI.100-1.pdf $N/ai/NIST.AI.100-1.pdf || true
curl -fsSL -o NIST.SP.800-53r5.pdf $N/SpecialPublications/NIST.SP.800-53r5.pdf || true
echo "Setup done."
