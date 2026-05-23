# W4H IOI Backend

This project takes a Wisdom Council interview transcript, extracts IOI claim metrics using Claude, calculates IOI scores, and exports the result to Excel.

## Pipeline

Transcript → Claude extraction → validated claim variables → IOI calculator → Excel export

## Main Formula

IOI = (B × F × D)^mass_weight × velocity^velocity_weight × sqrt(E × A)^credibility_weight × P^probability_weight × alignment_multiplier

Where:

- B = beneficiaries
- F = frequency
- D = density/depth
- S = stage
- T = time score
- E = evidence
- A = attribution
- P = probability of future success

Default velocity matches the graphic:

velocity = min(1.50, S / T)

You can change the mode to:

velocity = min(1.50, S * T)

by setting velocity_formula_mode to `multiply_by_time_score`.

## Setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt