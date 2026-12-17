# Results and error analysis

Test set: CUAD official test contracts (102 contracts, 15,401 clause chunks, 1,600 labelled). Thresholds were tuned on validation contracts only.

## Headline

| Metric | tfidf | distilroberta-base |
|---|---:|---:|
| Chunk micro-F1 | 0.575 | 0.481 |
| Chunk macro-F1 | 0.517 | 0.445 |
| Chunk macro AP | 0.557 | 0.474 |
| Contract-level F1 | 0.806 | 0.719 |
| Contract-level recall | 0.818 | 0.796 |
| Contract-level precision | 0.795 | 0.656 |

## Per clause type (test F1)

| Clause type | Tier | Support | tfidf | distilroberta-base |
|---|---|---:|---:|---:|
| Governing Law | info | 92 | 0.91 | 0.91 |
| Expiration Date | info | 84 | 0.80 | 0.77 |
| Insurance | medium | 117 | 0.71 | 0.77 |
| Renewal Term | medium | 32 | 0.81 | 0.76 |
| Anti-Assignment | high | 131 | 0.72 | 0.72 |
| Irrevocable Or Perpetual License | medium | 28 | 0.75 | 0.68 |
| No-Solicit Of Employees | medium | 20 | 0.71 | 0.67 |
| Cap On Liability | medium | 118 | 0.72 | 0.64 |
| License Grant | medium | 161 | 0.63 | 0.62 |
| Notice Period To Terminate Renewal | medium | 19 | 0.62 | 0.58 |
| Audit Rights | medium | 100 | 0.63 | 0.57 |
| Revenue/Profit Sharing | medium | 102 | 0.56 | 0.54 |
| Non-Compete | high | 61 | 0.61 | 0.54 |
| Minimum Commitment | high | 93 | 0.44 | 0.52 |
| Non-Disparagement | medium | 13 | 0.24 | 0.50 |
| Ip Ownership Assignment | high | 69 | 0.47 | 0.48 |
| Covenant Not To Sue | high | 50 | 0.61 | 0.48 |
| Liquidated Damages | high | 27 | 0.49 | 0.47 |
| Termination For Convenience | high | 41 | 0.49 | 0.47 |
| Warranty Duration | info | 20 | 0.55 | 0.47 |
| Change Of Control | high | 64 | 0.43 | 0.43 |
| Rofr/Rofo/Rofn | high | 63 | 0.51 | 0.42 |
| Non-Transferable License | info | 46 | 0.55 | 0.38 |
| Uncapped Liability | high | 16 | 0.53 | 0.36 |
| Exclusivity | high | 78 | 0.51 | 0.33 |
| Affiliate License-Licensor | info | 27 | 0.35 | 0.31 |
| Volume Restriction | medium | 31 | 0.39 | 0.28 |
| Affiliate License-Licensee | info | 33 | 0.42 | 0.24 |
| No-Solicit Of Customers | medium | 15 | 0.55 | 0.24 |
| Joint Ip Ownership | medium | 13 | 0.44 | 0.24 |
| Source Code Escrow | medium | 7 | 0.50 | 0.22 |
| Post-Termination Services | medium | 86 | 0.36 | 0.21 |
| Third Party Beneficiary | medium | 11 | 0.21 | 0.09 |
| Competitive Restriction Exception | medium | 28 | 0.19 | 0.09 |
| Most Favored Nation | high | 3 | 0.19 | 0.02 |
| Unlimited/All-You-Can-Eat-License | medium | 10 | 0.00 | 0.00 |

## Most common confusions (distilroberta-base)

A clause of the true type that also (wrongly) received the predicted type.

| True type | Also predicted as | Count |
|---|---|---:|
| Minimum Commitment | Price Restrictions | 59 |
| Non-Compete | Most Favored Nation | 49 |
| Cap On Liability | Uncapped Liability | 31 |
| Non-Compete | Third Party Beneficiary | 29 |
| License Grant | Non-Transferable License | 23 |
| Non-Compete | No-Solicit Of Customers | 22 |
| No-Solicit Of Employees | Most Favored Nation | 20 |
| Ip Ownership Assignment | Joint Ip Ownership | 20 |
| No-Solicit Of Employees | Third Party Beneficiary | 18 |
| License Grant | Affiliate License-Licensor | 18 |
| Irrevocable Or Perpetual License | Non-Transferable License | 18 |
| Volume Restriction | Price Restrictions | 17 |

### Change Of Control

Missed: 40 · spurious: 23 · support: 64

- **Missed** (score 0.01): "(b) Event of Default. An Event of Default shall mean any of the following occurrences:"
- **Missed** (score 0.01): "(h) anything analogous to any of the events described in Sections 16.1(c)-(k) - 16.1.6, inclusive, occurs under the laws of any applicable jurisdiction; or (i) the other Party ceases or threatens to cease to carry on…"
- **Spurious** (score 0.84): "(ix) which requires the Company or any successor or acquiror of the Company to make any payment to another Person as a result of a change of control of the Company;"
- **Spurious** (score 0.83): "2.3 Discontinuation of the JGC. The JGC shall continue to exist until the first to occur of: (a) the Parties mutually agreeing to disband the JGC; (b) in the event of AbbVie's exercise of its License Option, upon the…"

### Most Favored Nation

Missed: 1 · spurious: 249 · support: 3

- **Missed** (score 0.04): "If at any time on or prior to the earlier of (i) December 31, 2007, or (ii) the date on which Global Energy completes an initial public offering ("IPO") of its common stock, Global Energy sells additional common shares…"
- **Spurious** (score 0.17): "Subject to the goals, parameters and integration activities outlined in the integration plan, SPI shall (i) provide the employees of the Company with employee incentives under such terms and conditions as not less…"
- **Spurious** (score 0.14): "In addition, Developer covenants that, except as otherwise approved in writing by the Franchisor, Developer shall not, for a continuous, uninterrupted period commencing upon the expiration, termination or assignment of…"

### Uncapped Liability

Missed: 4 · spurious: 39 · support: 16

- **Missed** (score 0.34): "however that such limitation shall not apply to the extent that EKR or any EKR Indemnified Party is required to pay in excess of such amount to a third party in respect of a final judgment or order obtained by the…"
- **Missed** (score 0.66): "Notwithstanding any other provision of this Agreement, each party's total liability in respect of damages under this Agreement, any regulation or common law shall be limited to the sum of all amounts received from…"
- **Spurious** (score 0.82): "4. NO CONSEQUENTIAL DAMAGES, ETC.: IN NO EVENT SHALL ANY PARTY BE LIABLE FOR ANY SPECIAL, INDIRECT, INCIDENTAL, PUNITIVE, CONSEQUENTIAL, OR ANY SIMILAR DAMAGES WHETHER OR NOT CAUSED BY OR RESULTING FROM THE NEGLIGENCE…"
- **Spurious** (score 0.82): "C. LIABILITY UNDER THIS AGREEMENT FROM ANY AND ALL CAUSES, INCLUDING, BUT NOT LIMITED TO, PROGRAM MALFUNCTION OR OPERATIONAL NEGLIGENCE, SHALL BE LIMITED TO GENERAL MONEY DAMAGES IN AN AMOUNT NOT TO EXCEED THE TOTAL…"

### Competitive Restriction Exception

Missed: 26 · spurious: 16 · support: 28

- **Missed** (score 0.01): "Notwithstanding the foregoing, this Section 2.2 shall not be deemed to apply to agreements executed prior to the date of this Agreement between the HOF Entities and Johnson Controls, Inc. or any of its affiliates. 3"
- **Missed** (score 0.05): "(ii) to the extent such actions relate to the products listed on Exhibit D hereto in the countries listed therein, the products that the Agent either owns, has contracted to purchase or entered into a letter of intent…"
- **Spurious** (score 0.54): "(A) For a period of sixty (60) days from the last date of receipt by the Agent of the Roundup Sale Notice and any related Roundup Offering Materials as set forth in Section 10.6(a)(ii) (the "Exclusive Roundup Sale…"
- **Spurious** (score 0.52): "4.1.1. During the Term, VerticalNet shall have the exclusive right to arrange for the sale of ***** of the third party advertising inventory (which shall consist of a minimum of one advertisement per page on each of…"
