import datetime as _datetime


class _DateTime(_datetime.datetime):
    UTC = _datetime.timezone.utc


_datetime.datetime = _DateTime
