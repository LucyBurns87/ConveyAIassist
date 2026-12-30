"""Keyword rules used when no AI key is configured (demo mode)."""

# (regex, severity, finding title, recommendation, draft enquiry)
RULES = [
    (r"restrictive covenant|covenant[s]? (?:not|to)", "medium", "Restrictive covenants",
     "Obtain and review covenant deeds; confirm compliance and any breaches.",
     "Please confirm whether any covenants have been breached and supply copies of any consents or indemnity policies."),
    (r"possessory|qualified title|good leasehold", "high", "Non-absolute title",
     "Consider title insurance and the implications for the lender.",
     "Please explain why title is not absolute and provide any supporting evidence of ownership."),
    (r"\b(?:charge|mortgage)\b.*(?:dated|registered)|charges register", "medium", "Registered charge",
     "Ensure the charge will be redeemed on completion.",
     "Please confirm all registered charges will be discharged on or before completion and provide undertakings."),
    (r"restriction[: ]|form [a-z]\b", "medium", "Restriction on the register",
     "Check the restriction's requirements are met before completion.",
     "Please confirm how the restriction on the register will be complied with and provide any required certificates."),
    (r"ground rent.{0,60}(?:doubl|increas|review)|doubl\w+ (?:every|each)", "high", "Escalating ground rent",
     "Advise on mortgageability and long-term cost.", "Please provide ground rent history and confirm any review dates."),
    (r"service charge.{0,80}(?:arrears|outstanding|major works|section 20)", "medium", "Service charge / major works",
     "Review accounts and any planned works.", "Please provide service charge accounts and details of planned or recent major works."),
    (r"japanese knotweed|subsidence|flood|asbestos|damp|structural", "medium", "Environmental / structural issue",
     "Review further and consider a specialist report.", "Please provide full details of the issue, remediation and any guarantees."),
    (r"right of way|easement|overhead|sewer.{0,30}(?:under|crossing)|flying freehold", "medium", "Rights, easements or shared services",
     "Confirm impact on use and enjoyment.", "Please provide details of any rights benefiting or burdening the property."),
    (r"dispute|boundary (?:dispute|issue)|neighbour", "medium", "Disputes / boundary issues",
     "Review correspondence and plans.", "Please provide full details and correspondence on the dispute."),
]

# (document type, regex tested against the opening text) - first match wins
TYPE_KEYWORDS = [
    ("Official Copy of Register", r"proprietorship register|property register|title number"),
    ("Property Information Form (TA6)", r"property information form|ta6"),
    ("Fittings and Contents Form (TA10)", r"fittings and contents|ta10"),
    ("Leasehold Information Form (TA7)", r"leasehold information form|ta7"),
    ("Lease", r"\blease\b.*(?:lessee|lessor|demised)"),
    ("Contract", r"standard conditions of sale|special conditions|contract for sale"),
    ("Local Search", r"local land charge|con29|llc1"),
    ("Drainage and Water Search", r"drainage and water|con29dw"),
    ("Environmental Search", r"environmental|contaminated land"),
    ("Transfer Deed", r"\btr1\b|transfer of whole"),
    ("Mortgage Offer", r"mortgage offer"),
    ("EPC", r"energy performance"),
]
