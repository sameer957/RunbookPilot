# SAP Support Runbook

## RB-01 User account locked
Module: Basis | Level: L1
Symptoms: "user locked", "too many failed logins", "cannot log in"
Users may say: "my SAP account is locked", "I typed my password wrong too many times", "it says user is locked, please unlock", "can't log in, says locked", "locked out of SAP after password attempts", "please unlock my user id"
Does NOT cover: documents, records or sales orders locked by another user (lock entries), password reset or expiry without a lock, missing authorization after logging in, network/VPN/SAP GUI or SAP Logon connection problems, single sign-on or non-SAP system logins (Windows, email, portal), new user account requests
Fix: Open transaction SU01, enter the username, click Unlock. Ask user to reset password if forgotten.
Needs approval: yes

## RB-02 Missing authorization
Module: Basis | Level: L1
Symptoms: "no authorization", "not authorized to open screen"
Users may say: "it says I'm not authorized", "no access to this transaction", "I get a no authorization error", "can't open the screen, says no permission", "my access to this tcode is missing", "need access, getting not authorized"
Does NOT cover: locked user accounts or failed logins, documents locked by another user, requests for brand new roles or access design (new requests), functional errors inside a transaction the user can already open, batch jobs or interfaces failing with authorization errors on system/technical users, non-SAP application access
Fix: Ask the user to run transaction SU53 right after the error. It shows the missing authorization object. Add the matching role to the user in SU01 or PFCG, with manager approval.
Needs approval: yes

## RB-03 Batch job failed
Module: Basis | Level: L2
Symptoms: "job cancelled", "nightly job failed", "scheduled job did not run"
Users may say: "the overnight job didn't run", "background job got cancelled", "my scheduled report job failed", "job in SM37 shows cancelled", "the batch job stopped last night", "nightly run never finished"
Does NOT cover: online transactions crashing with a short dump while the user works, IDoc or interface messages in error, the F110 payment run failing, slow system performance with no job failure, requests to create or schedule a new job, non-SAP scheduler or ETL tool failures, the word "job" used for HR/personnel jobs or work tasks
Fix: Open SM37, find the job, view the job log. If the cause is a temporary lock or timeout, reschedule the job. If it is a data error, send to the module owner.
Needs approval: yes

## RB-04 ABAP short dump
Module: Basis | Level: L2
Symptoms: "ABAP runtime error", "dump", "program terminated"
Users may say: "SAP crashed with a runtime error", "got a short dump", "screen went to an error page with ABAP stuff", "program terminated suddenly", "red error dump when I run the report", "transaction crashes every time"
Does NOT cover: normal business error messages in the status bar (validation, missing data, period closed), SAP GUI client crashes or freezes on the user's PC, slow performance without a dump, authorization errors, printing or output failures, requests for program changes or new reports
Fix: Open ST22, find the dump, read the "what happened" section. If it is out of memory or timeout, retry with a smaller data selection. If it is a code error, escalate to the developer team (L3).
Needs approval: no (investigation only)

## RB-05 IDoc stuck in error
Module: Integration | Level: L2
Symptoms: "IDoc status 51", "IDoc failed", "order not received from partner"
Users may say: "customer order from EDI didn't come in", "IDoc is red", "partner says they sent it but we don't have it", "interface message failed", "IDoc stuck in error status", "EDI order missing in SAP"
Does NOT cover: sales orders entered manually with wrong data or pricing, outbound output/email/print not sent, non-IDoc interfaces such as APIs, PI/CPI or file transfers failing at the middleware, purchase orders not received by the vendor through email or portal, new partner or interface setup requests, master data missing outside an IDoc context
Fix: Open WE02 and read the error message. Fix the data issue (for example, a missing material number), then reprocess in BD87.
Needs approval: yes

## RB-06 Wrong price on sales order
Module: SD | Level: L2
Symptoms: "price incorrect", "discount missing", "wrong pricing on order"
Users may say: "customer price is wrong on the order", "the discount didn't apply", "sales order shows old price", "price on the order doesn't match the agreement", "pricing is off on my SO", "why is the price wrong"
Does NOT cover: purchase order or vendor invoice prices (MM/procurement side), material cost or standard price and valuation in CO, price differences in invoice verification, requests to set up new price lists or pricing procedures, tax calculation errors, pricing reports or analysis questions
Fix: Open the order, check the pricing condition tab. Check if the condition record is valid for the dates in VK13. Update or extend the record, then re-determine pricing.
Needs approval: yes

## RB-07 Posting period closed
Module: FI | Level: L1
Symptoms: "posting period closed", "cannot post invoice", "period not open"
Users may say: "it says the period is closed", "can't post, posting period not open", "trying to post to last month and it won't let me", "period is closed error when posting", "need the period opened to post", "FI posting blocked because of period"
Does NOT cover: payroll periods or HR time periods, MM material period (MMPV) or CO period locks needing different handling, invoices blocked for payment or by tolerances, invoice posting errors with other causes (missing data, tax, GL account), fiscal year-end closing tasks or reporting periods, authorization errors when posting
Fix: Open OB52 and check whether the period is open for that account type. Reopen only with finance team lead approval.
Needs approval: yes

## RB-08 Goods receipt fails
Module: MM | Level: L2
Symptoms: "cannot post goods receipt", "PO quantity exceeded", "MIGO error"
Users may say: "can't do the GR in MIGO", "goods receipt won't post", "says quantity more than PO", "MIGO giving error on receipt", "trying to receive the delivery and it fails", "over delivery error on goods receipt"
Does NOT cover: goods issues or stock transfers, the MM period being closed, invoice verification or vendor invoice issues, purchase order creation or approval/release problems, inbound delivery or warehouse management errors, material master data missing
Fix: Check the purchase order in ME23N for the remaining quantity. If the tolerance is too tight, ask the purchase team to adjust it. If the PO is closed, ask purchasing to reopen.
Needs approval: yes

## RB-09 Document locked by another user
Module: Basis | Level: L1
Symptoms: "locked by user", "being edited by another user"
Users may say: "says the order is locked by someone else", "can't change it, another user is editing", "record locked by my colleague", "document is being processed by another user", "the material is locked, someone has it open", "stuck lock, nobody is using it"
Does NOT cover: user accounts locked after failed logins, vendors or customers blocked for posting or payment, posting periods closed, missing authorization, data or tables locked by a running batch job that needs job analysis, locked or frozen screens on the user's PC
Fix: Open SM12, find the lock entry. Confirm the other user is not actively working, then delete the lock.
Needs approval: yes

## RB-10 Payment run failed
Module: FI | Level: L2
Symptoms: "payment run errors", "vendor not paid", "F110 failed"
Users may say: "the payment run had errors", "supplier says they didn't get paid", "F110 didn't pay some vendors", "vendor missing from payment proposal", "payment run failed last night", "invoices not picked up in the payment run"
Does NOT cover: incoming customer payments or cash application, payroll or employee salary payments, bank statement or bank interface/file transmission problems, payment terms or pricing questions, invoices blocked for payment by invoice verification, requests to set up a new vendor or bank
Fix: Open F110, view the payment run log. Common causes: missing bank details or blocked vendor. Fix the vendor master data, then rerun for the failed items.
Needs approval: yes
