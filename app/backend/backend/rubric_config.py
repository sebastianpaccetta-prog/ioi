"""
rubric_config.py

This is the central knob file for rubric score values.

Plain English:
If you want to change the official score mappings like:

- 5%-20% attribution => 0.20
- 51-200 beneficiaries => 0.60
- 4-6 engagements => 0.60
- deployed stage => 0.75

change them here.

This file is the source of truth for the .20, .05, .60, .75, etc.
"""

from typing import Any


RubricBin = dict[str, Any]


BENEFICIARY_BINS: list[RubricBin] = [
    {
        "label": "1-10 people",
        "min": 1,
        "max": 10,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.20,
    },
    {
        "label": "11-50 people",
        "min": 11,
        "max": 50,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.40,
    },
    {
        "label": "51-200 people",
        "min": 51,
        "max": 200,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.60,
    },
    {
        "label": "201-1000 people",
        "min": 201,
        "max": 1000,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.80,
    },
    {
        "label": "1000+ people",
        "min": 1000,
        "max": None,
        "min_inclusive": False,
        "max_inclusive": True,
        "score": 1.00,
    },
]


FREQUENCY_BINS: list[RubricBin] = [
    {
        "label": "one-time",
        "min": 1,
        "max": 1,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.20,
    },
    {
        "label": "2-3 times",
        "min": 2,
        "max": 3,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.40,
    },
    {
        "label": "4-6 times",
        "min": 4,
        "max": 6,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.60,
    },
    {
        "label": "7-12 times",
        "min": 7,
        "max": 12,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.80,
    },
    {
        "label": "12+ times",
        "min": 12,
        "max": None,
        "min_inclusive": False,
        "max_inclusive": True,
        "score": 1.00,
    },
]


TIME_MONTH_BINS: list[RubricBin] = [
    {
        "label": "<3 months",
        "min": 0,
        "max": 3,
        "min_inclusive": True,
        "max_inclusive": False,
        "score": 1.20,
    },
    {
        "label": "3-6 months",
        "min": 3,
        "max": 6,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 1.00,
    },
    {
        "label": "6-12 months",
        "min": 6,
        "max": 12,
        "min_inclusive": False,
        "max_inclusive": True,
        "score": 0.80,
    },
    {
        "label": "1-2 years",
        "min": 12,
        "max": 24,
        "min_inclusive": False,
        "max_inclusive": True,
        "score": 0.60,
    },
    {
        "label": "2-3 years",
        "min": 24,
        "max": 36,
        "min_inclusive": False,
        "max_inclusive": True,
        "score": 0.40,
    },
    {
        "label": "3+ years",
        "min": 36,
        "max": None,
        "min_inclusive": False,
        "max_inclusive": True,
        "score": 0.25,
    },
]


ATTRIBUTION_PERCENT_BINS: list[RubricBin] = [
    {
        "label": "<5%",
        "min": 0,
        "max": 5,
        "min_inclusive": True,
        "max_inclusive": False,
        "score": 0.05,
    },
    {
        "label": "5%-20%",
        "min": 5,
        "max": 20,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.20,
    },
    {
        "label": ">20%-50%",
        "min": 20,
        "max": 50,
        "min_inclusive": False,
        "max_inclusive": True,
        "score": 0.50,
    },
    {
        "label": ">50%-80%",
        "min": 50,
        "max": 80,
        "min_inclusive": False,
        "max_inclusive": True,
        "score": 0.80,
    },
    {
        "label": ">80%-100%",
        "min": 80,
        "max": 100,
        "min_inclusive": False,
        "max_inclusive": True,
        "score": 1.00,
    },
]


PROBABILITY_10_POINT_BINS: list[RubricBin] = [
    {
        "label": "1-2 out of 10",
        "min": 1,
        "max": 2,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.10,
    },
    {
        "label": "3-4 out of 10",
        "min": 3,
        "max": 4,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.30,
    },
    {
        "label": "5-6 out of 10",
        "min": 5,
        "max": 6,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.50,
    },
    {
        "label": "7-8 out of 10",
        "min": 7,
        "max": 8,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.70,
    },
    {
        "label": "9-10 out of 10",
        "min": 9,
        "max": 10,
        "min_inclusive": True,
        "max_inclusive": True,
        "score": 0.90,
    },
]


STAGE_KEYWORD_RULES: list[dict[str, Any]] = [
    {
        "label": "S4 Scale",
        "score": 1.00,
        "keywords": [
            "scale",
            "scaling",
            "systemic",
            "expanded",
            "multiple sites",
            "multiple chapters",
        ],
    },
    {
        "label": "S3 Deploy",
        "score": 0.75,
        "keywords": [
            "fully deployed",
            "deployed",
            "launched",
            "running",
            "finished",
            "completed",
            "in use",
            "active",
            "put on",
            "held the event",
        ],
    },
    {
        "label": "S2 Prototype",
        "score": 0.50,
        "keywords": [
            "prototype",
            "pilot",
            "testing",
            "tested",
            "early version",
            "first version",
        ],
    },
    {
        "label": "S1 Design",
        "score": 0.25,
        "keywords": [
            "design",
            "planning",
            "planned",
            "sketching",
            "proposal",
            "not launched yet",
        ],
    },
    {
        "label": "S0 Idea",
        "score": 0.10,
        "keywords": [
            "idea",
            "concept",
            "thinking about",
            "not started",
        ],
    },
]


EVIDENCE_KEYWORD_RULES: list[dict[str, Any]] = [
    {
        "label": "E4 Audited",
        "score": 1.00,
        "keywords": [
            "audited",
            "independent audit",
            "independent evaluation",
            "rigorous evaluation",
            "randomized",
            "rct",
        ],
    },
    {
        "label": "E3 Third-party",
        "score": 0.75,
        "keywords": [
            "third-party",
            "third party",
            "external validation",
            "partner confirmed",
            "school confirmed",
            "organization confirmed",
        ],
    },
    {
        "label": "E2 Documented",
        "score": 0.50,
        "keywords": [
            "testimonial",
            "testimonials",
            "attendance",
            "survey",
            "surveys",
            "tracking data",
            "metrics",
            "social media",
            "posts",
            "screenshots",
            "records",
            "documentation",
            "feedback form",
        ],
    },
    {
        "label": "E1 Anecdotal",
        "score": 0.25,
        "keywords": [
            "self-report",
            "self report",
            "people said",
            "asked them",
            "what they learned",
            "feedback",
            "anecdotal",
            "not much",
            "not tracking",
            "no tracking",
            "nothing formal",
            "aren't really taking too much",
        ],
    },
    {
        "label": "E0 None",
        "score": 0.00,
        "keywords": [
            "no evidence",
            "no proof",
            "no feedback",
            "no data",
        ],
    },
]