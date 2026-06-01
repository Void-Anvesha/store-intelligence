from datetime import timedelta


def is_staff_member(dwell_seconds: int) -> bool:
    return dwell_seconds >= int(timedelta(hours=3).total_seconds())
