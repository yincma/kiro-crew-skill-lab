def amount_due(price, points):
    """Return the amount to pay after applying event points."""
    return max(0, price - max(0, points))
