# Inventory Discrepancy Triage (Buyer II)

## Goal
Resolve inventory discrepancies quickly to protect service level, reduce spoilage, and maintain accurate replenishment.

## Triage Steps
1. **Confirm the problem** (system vs count)
   - Pull system on-hand
   - Compare to cycle count / warehouse count
2. **Classify severity**
   - Critical: service impact likely (DOS < 2) OR high value variance
   - Moderate: variance > threshold but service stable
3. **Root cause hypotheses**
   - Receiving error (not posted, UOM mismatch)
   - Mis-pick or mis-ship
   - Data entry / item substitution
   - Damage/shrink
4. **Corrective action**
   - Adjust inventory with documented reason
   - Trigger re-count if needed
   - Update replenishment logic (temporary override)
5. **Prevent recurrence**
   - SOP refresh with warehouse/receiving
   - Vendor packaging/UOM clarification
   - Training or system configuration update
