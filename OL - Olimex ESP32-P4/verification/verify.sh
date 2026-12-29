#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
kicad-cli sch erc --exit-code-violations -o verification/erc.rpt design/*.kicad_sch
kicad-cli pcb drc --exit-code-violations --all-track-errors --schematic-parity -o verification/saved.rpt design/*.kicad_pcb
kicad-cli pcb drc --exit-code-violations --all-track-errors --refill-zones --schematic-parity -o verification/drc.rpt design/*.kicad_pcb
