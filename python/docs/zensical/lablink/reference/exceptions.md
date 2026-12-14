# Exceptions

All errors raised by the Lablink API derive from `LablinkApiError`. The error carries the server's `status_code` and `response` for programmatic handling.

For example:

```python
from pypalmsens.lablink import LablinkApiError

try:
    session = r(local.login('bob', 'wrongpassword'))
except LablinkApiError as e:
    print(f'rejected: {e}')
```

**Classes:**

- [`LablinkApiError`][pypalmsens.lablink.LablinkApiError] – Base class for API errors
- [`LablinkClientError`][pypalmsens.lablink.LablinkClientError] – Client errors (4xx)
- [`LablinkServerError`][pypalmsens.lablink.LablinkServerError] – Server errors (5xx)
- [`NoActiveMeasurementError`][pypalmsens.lablink.NoActiveMeasurementError] – No active measurement

::: pypalmsens.lablink.LablinkApiError
::: pypalmsens.lablink.NoActiveMeasurementError
::: pypalmsens.lablink.LablinkClientError
::: pypalmsens.lablink.LablinkServerError
