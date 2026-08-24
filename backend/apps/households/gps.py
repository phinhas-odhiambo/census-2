from __future__ import annotations


def classify_gps_accuracy(accuracy: float) -> str:
    """Classify GPS quality without treating quality as coordinate validity."""
    if accuracy <= 10:
        return "good"
    if accuracy <= 15:
        return "fair"
    return "poor"
