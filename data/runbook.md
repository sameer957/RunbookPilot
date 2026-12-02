# SAP Support Runbook

## RB-01 User account locked
Module: Basis | Level: L1
Symptoms: "user locked", "too many failed logins", "cannot log in"
Fix: Open transaction SU01, enter the username, click Unlock. Ask user to reset password if forgotten.
Needs approval: yes

## RB-02 Missing authorization
Module: Basis | Level: L1
Symptoms: "no authorization", "not authorized to open screen"
Fix: Ask the user to run transaction SU53 right after the error. It shows the missing authorization object. Add the matching role to the user in SU01 or PFCG, with manager approval.
Needs approval: yes

## RB-03 Batch job failed
Module: Basis | Level: L2
Symptoms: "job cancelled", "nightly job failed", "scheduled job did not run"
Fix: Open SM37, find the job, view the job log. If the cause is a temporary lock or timeout, reschedule the job. If it is a data error, send to the module owner.
Needs approval: yes

## RB-04 ABAP short dump
Module: Basis | Level: L2
Symptoms: "ABAP runtime error", "dump", "program terminated"
Fix: Open ST22, find the dump, read the "what happened" section. If it is out of memory or timeout, retry with a smaller data selection. If it is a code error, escalate to the developer team (L3).
Needs approval: no (investigation only)

## RB-05 IDoc stuck in error
Module: Integration | Level: L2
Symptoms: "IDoc status 51", "IDoc failed", "order not received from partner"
Fix: Open WE02 and read the error message. Fix the data issue (for example, a missing material number), then reprocess in BD87.
Needs approval: yes

## RB-06 Wrong price on sales order
Module: SD | Level: L2
Symptoms: "price incorrect", "discount missing", "wrong pricing on order"
Fix: Open the order, check the pricing condition tab. Check if the condition record is valid for the dates in VK13. Update or extend the record, then re-determine pricing.
Needs approval: yes

## RB-07 Posting period closed
Module: FI | Level: L1
Symptoms: "posting period closed", "cannot post invoice", "period not open"
Fix: Open OB52 and check whether the period is open for that account type. Reopen only with finance team lead approval.
Needs approval: yes

## RB-08 Goods receipt fails
Module: MM | Level: L2
Symptoms: "cannot post goods receipt", "PO quantity exceeded", "MIGO error"
Fix: Check the purchase order in ME23N for the remaining quantity. If the tolerance is too tight, ask the purchase team to adjust it. If the PO is closed, ask purchasing to reopen.
Needs approval: yes

## RB-09 Document locked by another user
Module: Basis | Level: L1
Symptoms: "locked by user", "being edited by another user"
Fix: Open SM12, find the lock entry. Confirm the other user is not actively working, then delete the lock.
Needs approval: yes

## RB-10 Payment run failed
Module: FI | Level: L2
Symptoms: "payment run errors", "vendor not paid", "F110 failed"
Fix: Open F110, view the payment run log. Common causes: missing bank details or blocked vendor. Fix the vendor master data, then rerun for the failed items.
Needs approval: yes