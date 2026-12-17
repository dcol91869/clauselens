# Results and error analysis

Test set: CUAD official test contracts (102 contracts, 15,401 clause chunks, 1,600 labelled). Thresholds were tuned on validation contracts only.

## Headline

| Metric | tfidf | deberta-v3-small |
|---|---:|---:|
| Chunk micro-F1 | 0.575 | 0.365 |
| Chunk macro-F1 | 0.517 | 0.355 |
| Chunk macro AP | 0.557 | 0.335 |
| Contract-level F1 | 0.806 | 0.663 |
| Contract-level recall | 0.818 | 0.821 |
| Contract-level precision | 0.795 | 0.556 |

## Per clause type (test F1)

| Clause type | Tier | Support | tfidf | deberta-v3-small |
|---|---|---:|---:|---:|
| Governing Law | info | 92 | 0.91 | 0.85 |
| Renewal Term | medium | 32 | 0.81 | 0.79 |
| Expiration Date | info | 84 | 0.80 | 0.69 |
| Anti-Assignment | high | 131 | 0.72 | 0.68 |
| Cap On Liability | medium | 118 | 0.72 | 0.68 |
| Insurance | medium | 117 | 0.71 | 0.62 |
| Audit Rights | medium | 100 | 0.63 | 0.59 |
| Notice Period To Terminate Renewal | medium | 19 | 0.62 | 0.59 |
| License Grant | medium | 161 | 0.63 | 0.59 |
| No-Solicit Of Employees | medium | 20 | 0.71 | 0.53 |
| Irrevocable Or Perpetual License | medium | 28 | 0.75 | 0.52 |
| Non-Transferable License | info | 46 | 0.55 | 0.45 |
| Revenue/Profit Sharing | medium | 102 | 0.56 | 0.44 |
| Warranty Duration | info | 20 | 0.55 | 0.38 |
| Non-Compete | high | 61 | 0.61 | 0.38 |
| Exclusivity | high | 78 | 0.51 | 0.38 |
| Minimum Commitment | high | 93 | 0.44 | 0.35 |
| Ip Ownership Assignment | high | 69 | 0.47 | 0.31 |
| Uncapped Liability | high | 16 | 0.53 | 0.31 |
| No-Solicit Of Customers | medium | 15 | 0.55 | 0.29 |
| Affiliate License-Licensee | info | 33 | 0.42 | 0.29 |
| Affiliate License-Licensor | info | 27 | 0.35 | 0.28 |
| Covenant Not To Sue | high | 50 | 0.61 | 0.26 |
| Rofr/Rofo/Rofn | high | 63 | 0.51 | 0.26 |
| Termination For Convenience | high | 41 | 0.49 | 0.24 |
| Post-Termination Services | medium | 86 | 0.36 | 0.23 |
| Volume Restriction | medium | 31 | 0.39 | 0.21 |
| Change Of Control | high | 64 | 0.43 | 0.18 |
| Competitive Restriction Exception | medium | 28 | 0.19 | 0.12 |
| Third Party Beneficiary | medium | 11 | 0.21 | 0.10 |
| Joint Ip Ownership | medium | 13 | 0.44 | 0.08 |
| Liquidated Damages | high | 27 | 0.49 | 0.06 |
| Non-Disparagement | medium | 13 | 0.24 | 0.03 |
| Most Favored Nation | high | 3 | 0.19 | 0.01 |
| Unlimited/All-You-Can-Eat-License | medium | 10 | 0.00 | 0.00 |
| Source Code Escrow | medium | 7 | 0.50 | 0.00 |

## Most common confusions (deberta-v3-small)

A clause of the true type that also (wrongly) received the predicted type.

| True type | Also predicted as | Count |
|---|---|---:|
| Minimum Commitment | Liquidated Damages | 52 |
| Cap On Liability | Uncapped Liability | 45 |
| License Grant | Affiliate License-Licensee | 38 |
| Non-Compete | Liquidated Damages | 35 |
| Rofr/Rofo/Rofn | Liquidated Damages | 34 |
| License Grant | Affiliate License-Licensor | 33 |
| License Grant | Non-Transferable License | 32 |
| Rofr/Rofo/Rofn | Most Favored Nation | 28 |
| Post-Termination Services | Liquidated Damages | 26 |
| Non-Compete | Most Favored Nation | 23 |
| License Grant | Irrevocable Or Perpetual License | 23 |
| Non-Transferable License | Affiliate License-Licensor | 22 |

### Change Of Control

Missed: 47 · spurious: 107 · support: 64

- **Missed** (score 0.00): "(b) Event of Default. An Event of Default shall mean any of the following occurrences:"
- **Missed** (score 0.00): "(h) anything analogous to any of the events described in Sections 16.1(c)-(k) - 16.1.6, inclusive, occurs under the laws of any applicable jurisdiction; or (i) the other Party ceases or threatens to cease to carry on…"
- **Spurious** (score 0.56): "You further covenant and agree that, for a continuous period of two (2) years after (1) the expiration of this Agreement, (2) the non-renewal of this Agreement, (3) the termination of this Agreement, and/or (4) a…"
- **Spurious** (score 0.55): "Neither party shall, during the term of this Agreement and for one (1) year after its termination, solicit for hire as an employee, consultant or otherwise any of the other party's personnel who have had direct…"

### Most Favored Nation

Missed: 2 · spurious: 239 · support: 3

- **Missed** (score 0.02): "Airspan warrants that during the term of this Agreement, the prices at which Airspan sells to Distributor products supplied under this Agreement shall be no less favorable to the Distributor than those prices at which…"
- **Missed** (score 0.05): "If at any time on or prior to the earlier of (i) December 31, 2007, or (ii) the date on which Global Energy completes an initial public offering ("IPO") of its common stock, Global Energy sells additional common shares…"
- **Spurious** (score 0.14): "During the Term (including any renewal Term, if any), in the event that MusclePharm shall determine to develop and introduce a new Product into the market, MusclePharm shall provide the AS Parties with a sample of the…"
- **Spurious** (score 0.13): "Subject to the terms and conditions of this Agreement, HEMISPHERX agrees to exclusively supply Product to SCIEN in the Territory with a minimum expiry of 6 months from the date of shipment. B."

### Uncapped Liability

Missed: 3 · spurious: 55 · support: 16

- **Missed** (score 0.13): "however that such limitation shall not apply to the extent that EKR or any EKR Indemnified Party is required to pay in excess of such amount to a third party in respect of a final judgment or order obtained by the…"
- **Missed** (score 0.65): "Notwithstanding any other provision of this Agreement, each party's total liability in respect of damages under this Agreement, any regulation or common law shall be limited to the sum of all amounts received from…"
- **Spurious** (score 0.79): "C. LIABILITY UNDER THIS AGREEMENT FROM ANY AND ALL CAUSES, INCLUDING, BUT NOT LIMITED TO, PROGRAM MALFUNCTION OR OPERATIONAL NEGLIGENCE, SHALL BE LIMITED TO GENERAL MONEY DAMAGES IN AN AMOUNT NOT TO EXCEED THE TOTAL…"
- **Spurious** (score 0.78): "IN NO EVENT SHALL SELLER BE LIABLE FOR SPECIAL, INCIDENTAL, CONSEQUENTIAL OR EXEMPLARY DAMAGES."

### Competitive Restriction Exception

Missed: 21 · spurious: 83 · support: 28

- **Missed** (score 0.00): "The parties acknowledge that the foregoing will not prevent CNET from displaying text links and other references to Competing Computer Products Retailers as reasonably necessary to provide appropriate editorial and…"
- **Missed** (score 0.01): "Notwithstanding the foregoing, this Section 2.2 shall not be deemed to apply to agreements executed prior to the date of this Agreement between the HOF Entities and Johnson Controls, Inc. or any of its affiliates. 3"
- **Spurious** (score 0.41): "(d) Non-Solicitation by Monsanto. Monsanto agrees that for the duration of the Noncompetition Period and for the two years thereafter, without the prior written consent of the Agent, it will not, nor will it permit any…"
- **Spurious** (score 0.41): "(e) Noncompetition Upon Termination. In the event of a termination of this Agreement by Monsanto pursuant to Section 10.4(a)(2) hereof, or by the Agent pursuant to Section 10.6(c)(1) hereof, then notwithstanding the…"
