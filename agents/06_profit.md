# 6. Profit — numbers
- FBA fee: from Amazon's FBA Revenue Calculator for a similar ASIN (same size/weight tier). Record `fba_fee_source`.
- Freight per unit: sea to FBA (or air for test) from the factory quote or a freight estimate; duty rate from HTS code (include current tariffs on China).
- `run.py` computes landed cost, net profit, margin, ROI, breakeven, first order (mid-competitor daily units × 60 days + 15%, clamped 300–1,000) and cash needed.
- Prices are judged on the 12-month median, never a temporary spike.
Gates: net margin ≥30%, ROI ≥80%.
