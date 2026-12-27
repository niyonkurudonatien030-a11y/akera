"""Quality gate. Milk: a lactometer reading is compared with the range the two parties wrote into their deal.
Everything else: a person says, with a photo, whether the goods match what the listing says (and the agreed temperature).

IMPORTANT: this is NOT a food-safety decision. Akera never decides what is "safe" to eat or use.
It only compares a human-entered number with numbers the parties themselves agreed on.
"""
from ..common import ApiError


def evaluate(reading_sg, temperature_c, photo_legible, tx, as_described=None, note=None):
    """Return (result, detail) for a quality check against a transaction row."""
    if not photo_legible:
        return "REDO_REQUIRED", "The photo is not clear enough. Retake it so the goods can be seen well."
    if tx["item"] != "milk":
        return _described(as_described, temperature_c, tx["max_temperature_c"], note)
    if reading_sg is None:
        return "REDO_REQUIRED", "Enter the reading you see on the lactometer scale."
    return _compare(reading_sg, temperature_c, tx["min_lactometer"], tx["max_lactometer"], tx["max_temperature_c"])


def _described(ok, temp, tmax, note):
    if ok is None:
        return "REDO_REQUIRED", "Say whether the goods match the listing."
    if not ok:
        if not note or len(note) < 5:
            raise ApiError("Write what does not match the listing", 422)
        return "NOT_AS_DESCRIBED", f"Does not match the listing: {note}. The buyer must decide."
    if tmax is not None and temp is not None and temp > tmax:
        return "OUTSIDE_AGREED_RANGE", f"Temperature {temp:g}\u00b0C is above the agreed maximum {tmax:g}\u00b0C. The buyer must decide before delivery."
    return "AS_DESCRIBED", "The person who checked says the goods match the listing (not a safety certificate)."


def _compare(reading, temp, lo, hi, tmax):
    if lo is None and hi is None and tmax is None:
        return "NO_AGREED_RANGE", ("No quality range was agreed in this deal. The record is saved; "
                                   "the buyer decides on delivery.")
    problems = []
    if lo is not None and reading < lo:
        problems.append(f"reading {reading:.3f} is below the agreed minimum {lo:.3f}")
    if hi is not None and reading > hi:
        problems.append(f"reading {reading:.3f} is above the agreed maximum {hi:.3f}")
    if tmax is not None and temp is not None and temp > tmax:
        problems.append(f"temperature {temp:g}\u00b0C is above the agreed maximum {tmax:g}\u00b0C")
    if problems:
        return "OUTSIDE_AGREED_RANGE", "; ".join(problems).capitalize() + ". The buyer must decide before delivery."
    return "WITHIN_AGREED_RANGE", "The entered reading is inside the range agreed in this deal (not a safety certificate)."
