from math import pow


def calculate_cagr(start, end, years):
    """
    CAGR = ((End / Start) ** (1/Years) - 1) * 100

    Returns:
        (value, flag)
    """

    if years <= 0:
        return None, "INVALID_PERIOD"

    if start == 0:
        return None, "ZERO_BASE"

    if start > 0 and end > 0:
        cagr = (pow(end / start, 1 / years) - 1) * 100
        return round(cagr, 2), None

    if start > 0 and end < 0:
        return None, "DECLINE_TO_LOSS"

    if start < 0 and end > 0:
        return None, "TURNAROUND"

    if start < 0 and end < 0:
        return None, "BOTH_NEGATIVE"

    return None, "INSUFFICIENT"


def calculate_cagr_with_data(values, years):
    """
    values = oldest -> newest

    Example:
    [100, 120, 150, 170, 200]
    """

    if len(values) < years + 1:
        return None, "INSUFFICIENT"

    start = values[-(years + 1)]
    end = values[-1]

    return calculate_cagr(start, end, years)
