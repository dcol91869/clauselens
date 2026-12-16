"""Clause categories (CUAD v1) and an illustrative review-priority tier for each.

CUAD has 41 categories. Four are document metadata rather than clauses (Document Name, Parties,
Agreement Date, Effective Date) and are better handled by entity extraction, so this project models
the remaining 37 clause types.

`REVIEW_TIER` reflects one reviewer's view of where a commercial lawyer would usually look first.
It's a triage aid, not legal advice, and is meant to be tuned per practice or matter type.
"""

from __future__ import annotations

METADATA = ["Document Name", "Parties", "Agreement Date", "Effective Date"]

LABELS: list[str] = [
    "Expiration Date",
    "Renewal Term",
    "Notice Period To Terminate Renewal",
    "Governing Law",
    "Most Favored Nation",
    "Competitive Restriction Exception",
    "Non-Compete",
    "Exclusivity",
    "No-Solicit Of Customers",
    "No-Solicit Of Employees",
    "Non-Disparagement",
    "Termination For Convenience",
    "Rofr/Rofo/Rofn",
    "Change Of Control",
    "Anti-Assignment",
    "Revenue/Profit Sharing",
    "Price Restrictions",
    "Minimum Commitment",
    "Volume Restriction",
    "Ip Ownership Assignment",
    "Joint Ip Ownership",
    "License Grant",
    "Non-Transferable License",
    "Affiliate License-Licensor",
    "Affiliate License-Licensee",
    "Unlimited/All-You-Can-Eat-License",
    "Irrevocable Or Perpetual License",
    "Source Code Escrow",
    "Post-Termination Services",
    "Audit Rights",
    "Uncapped Liability",
    "Cap On Liability",
    "Liquidated Damages",
    "Warranty Duration",
    "Insurance",
    "Covenant Not To Sue",
    "Third Party Beneficiary",
]
LABEL2ID = {label: i for i, label in enumerate(LABELS)}

HIGH = {
    "Uncapped Liability",
    "Non-Compete",
    "Exclusivity",
    "Change Of Control",
    "Anti-Assignment",
    "Most Favored Nation",
    "Liquidated Damages",
    "Ip Ownership Assignment",
    "Termination For Convenience",
    "Minimum Commitment",
    "Covenant Not To Sue",
    "Rofr/Rofo/Rofn",
    "Price Restrictions",
}
MEDIUM = {
    "Cap On Liability",
    "No-Solicit Of Customers",
    "No-Solicit Of Employees",
    "Non-Disparagement",
    "Competitive Restriction Exception",
    "Volume Restriction",
    "Joint Ip Ownership",
    "License Grant",
    "Irrevocable Or Perpetual License",
    "Unlimited/All-You-Can-Eat-License",
    "Source Code Escrow",
    "Audit Rights",
    "Revenue/Profit Sharing",
    "Renewal Term",
    "Notice Period To Terminate Renewal",
    "Third Party Beneficiary",
    "Insurance",
    "Post-Termination Services",
}
REVIEW_TIER = {label: ("high" if label in HIGH else "medium" if label in MEDIUM else "info") for label in LABELS}
