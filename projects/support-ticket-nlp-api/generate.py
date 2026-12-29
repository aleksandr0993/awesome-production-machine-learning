"""Seeded synthetic support tickets for topic routing."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_SEED = 11
LABELS = ("billing", "technical", "account", "shipping")

TEMPLATES = {
    "billing": [
        "I was charged twice for invoice {n} and need a refund",
        "The subscription price on my receipt does not match the plan",
        "Please explain the extra tax line on bill {n}",
        "My card was declined but the payment still shows as pending",
        "Can you send a VAT invoice for order {n}",
        "The renewal amount looks wrong after the last payment",
        "I need a credit note for the unused billing period",
    ],
    "technical": [
        "The dashboard returns a 500 error when I open report {n}",
        "API requests time out after the latest deploy",
        "CSV export is empty even though the table has rows",
        "Login works but the app freezes on the settings page",
        "Webhook retries keep failing with status 502",
        "The mobile app crashes when I upload a file",
        "Search results stay blank after I refresh the page",
    ],
    "account": [
        "I cannot reset the password for user {n}",
        "Please change the email address on my profile",
        "Two-factor codes never arrive on my phone",
        "I need to add a teammate and update permissions",
        "The account is locked after too many login attempts",
        "Please close the unused workspace and revoke access",
        "I lost access after changing my phone number",
    ],
    "shipping": [
        "Package {n} is late and tracking has not updated",
        "The courier left the parcel at the wrong address",
        "I received a damaged box and need a replacement",
        "Can I change the delivery window for order {n}",
        "The shipment status still says label created",
        "The warehouse marked the order as delivered too early",
        "Please hold the parcel at the pickup point",
    ],
}

SHARED = [
    "please help with order {n}",
    "this is urgent and I need an update today",
    "following up again about the same request",
    "the last reply did not solve the problem",
    "can someone check the status and write back",
    "I already sent the details yesterday",
]

NOISE = [
    "please help",
    "this is urgent",
    "thanks in advance",
    "following up again",
    "see details below",
]


def generate_tickets(n_per_label: int = 80, seed: int = DEFAULT_SEED) -> pd.DataFrame:
    if n_per_label < 10:
        raise ValueError("n_per_label must be at least 10")

    rng = np.random.default_rng(seed)
    rows: list[dict[str, str | int]] = []
    ticket_id = 1
    for label in LABELS:
        templates = TEMPLATES[label]
        for _ in range(n_per_label):
            number = int(rng.integers(1000, 9999))
            if rng.random() < 0.22:
                text = SHARED[int(rng.integers(0, len(SHARED)))].format(n=number)
            else:
                template = templates[int(rng.integers(0, len(templates)))]
                text = template.format(n=number)
            if rng.random() < 0.55:
                text = f"{text}. {NOISE[int(rng.integers(0, len(NOISE)))]}"
            if rng.random() < 0.18:
                other = LABELS[int(rng.integers(0, len(LABELS)))]
                if other != label:
                    extra = TEMPLATES[other][int(rng.integers(0, len(TEMPLATES[other])))]
                    text = f"{text}. also: {extra.format(n=number)}"
            rows.append({"ticket_id": ticket_id, "text": text, "label": label})
            ticket_id += 1

    frame = pd.DataFrame(rows)
    return frame.sample(frac=1.0, random_state=seed).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic support tickets")
    parser.add_argument("--n-per-label", type=int, default=80)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output", type=Path, default=Path("data/generated/tickets.csv"))
    args = parser.parse_args()
    frame = generate_tickets(n_per_label=args.n_per_label, seed=args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    print(f"wrote {len(frame)} rows to {args.output}")


if __name__ == "__main__":
    main()
