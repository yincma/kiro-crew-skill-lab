def amount_due(price, points):
    """Demonstration only. Negative points are deliberately left unhandled."""
    return max(0, price - points)
