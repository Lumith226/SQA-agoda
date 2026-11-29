# Group 4 - Selected acceptance rules and requirement basis

Requirements in the supplied thesis are supplemented by explicitly labelled group acceptance criteria and observable interface contracts. Source code identifies the target and current interface, not automatically the correct business result. The group does not claim the thesis specifies a universal 500-character backend limit, an all-Vietnamese admin menu, or one common average/weighted rating.

The following are the explicitly selected test contracts. They are not claimed to be verbatim requirements from the thesis. Existing code is evidence of current behaviour, not automatic proof of correct behaviour.

## BR-GUI-01
Prices must be readable; the promotion-card whole-VND criterion is explicit for this test set.

Basis and trace: Group display criterion; Appendix D; SYS-RVP-01

## BR-GUI-02
The tested promotion page must fit the 390x844 viewport without horizontal overflow.

Basis and trace: Group viewport criterion; Appendix D; SYS-RVP-03

## BR-REV-01
Only authenticated customers may create reviews; the saved author is the authenticated user.

Basis and trace: Thesis feature description + authenticated review flow; UT-REV-03/04; API-REV-02/03

## BR-REV-02
The selected rating contract is an integer from 1 through 5. Test values 0 and 6 must be rejected by the backend.

Basis and trace: Group validation criterion aligned with the 1–5 UI; UT-REV-05/06; API-REV-04/05

## BR-REV-03
A submitted review needs a nonblank comment. Whitespace alone is invalid.

Basis and trace: Group validation criterion aligned with the explicit FE validation; UT-REV-07/08; API-REV-06/07

## BR-REV-04
The visible FE comment control accepts at most 500 characters. The 499/500/501 tests use A characters to avoid Unicode counting or trim ambiguity.

Basis and trace: Observable UI control contract, not an asserted thesis-wide API limit; SYS-RVP-14/42/43

## BR-REV-05
A user can edit or delete their own review; another user must not mutate it.

Basis and trace: Ownership acceptance rule; UT-REV-09/10/11/12; API-REV-08/09/10/11; SYS-RVP-37/40/45/46

## BR-REV-06
Review creation, update and deletion must leave hotel review_count and avg_star consistent with its remaining review rows; no reviews means count=0 and average=0.

Basis and trace: Selected statistics rule; UT-REV-03/09/11; API-REV-02/10; SYS-RVP-26/27/46

## BR-REV-07
Unicode must survive storage/display. Script markup may be stored as literal text; the tested FE must not execute it.

Basis and trace: Text contract and Appendix F sample; UT-REV-13/14; API-REV-12/13; SYS-RVP-15/16

## BR-PRM-01
A management request requires authentication. Admin-labelled tests use an actual Admin JWT.

Basis and trace: Group management-access criterion; UT-PRM-59; API-PRM-09; negative update/delete/link tests

## BR-PRM-02
A campaign's start date must precede its end date. Active selection also requires is_active and start<=now<=end.

Basis and trace: Selected date/eligibility rule; UT-PRM-04/24/40/55/56; API-PRM-05/32/39; SYS-RVP-22/23/33/34/47/48

## BR-PRM-03
The tested percentage range is 0..100 inclusive; negative percentage/amount is invalid. Zero is permitted for a fixed-amount-only or no-discount record in this test contract.

Basis and trace: Explicit group criterion resolving the previous 0<x inconsistency; UT-PRM-05/20/21/22/23/47; API-PRM-06/28/29/30/31

## BR-PRM-04
For the tested examples, percent discount is price*percent/100; a positive amount caps that percentage when both are provided. An amount-only campaign subtracts its fixed amount.

Basis and trace: Selected calculation examples; UT-PRM-10/46/48/50; SYS-RVP-22/32. Oversized fixed-amount behaviour is not established by these examples.

## BR-PRM-05
A room-level nonzero override takes precedence; zero uses the header value under the current serialization contract.

Basis and trace: Interface contract; UT-PRM-25/30/51/52/53/54

## BR-PRM-06
A valid campaign cannot discount an unlinked room. Hotel counts are distinct hotel IDs, not room counts.

Basis and trace: Association rule; SYS-RVP-24/49; SQL CheckDB

## BR-PRM-07
An inactive or expired campaign page must not advertise an active discounted offer under the selected acceptance criterion.

Basis and trace: Group promotion-availability criterion; SYS-RVP-33/34

## BR-PRM-08
A promoted hotel's search card should identify its active offer under this group's content criterion.

Basis and trace: Explicit group UI criterion; SYS-RVP-36; no claim of an incorrect charged amount from this case alone

## BR-TEST-01
Rejected writes must not leave unintended rows; an update retains the existing ID; each test restores the complete BEFORE data state.

Basis and trace: Assignment CheckDB and Rollback requirements; native rollback audits

## BR-TEST-02
The local promotion list must render within 5 seconds under the recorded conditions; a single local observation does not establish production load performance.

Basis and trace: Group NFR threshold; SYS-RVP-41

## BR-OTHER-01
Hotel, room and booking tests retain their submitted per-case inputs and expected contracts. Their detailed results remain in their own sheets.

Basis and trace: Supplied tests; do not infer every booking requirement from the Reviews_Promos feature

## Revision and limits
System IDs were reassigned in the 28 November revision; use Case_ID_Map. The old weighted-score equality case was retired. Current SYS-RVP-27 verifies the arithmetic average of actual review rows, not the weighted display score.

The 500-character criterion applies to the current FE control. No general backend/API length requirement has been established. Promotion percent 0..100 is inclusive under this selected test set. Missing feedback is separate from persistence. Hiding edit/delete buttons does not prove backend ownership enforcement.

Current focused results: system 49 (43 PASS, 6 FAIL); unit/component Promotions + Reviews 73 (52 PASS, 21 FAIL); API Promotions + Reviews 64 (44 PASS, 20 FAIL). No business code was modified to make failed cases pass.