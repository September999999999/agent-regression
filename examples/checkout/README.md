# Two passing tests can hide a $4.99 checkout bug

Orders of $50 or more qualify for free shipping. A checkout function checks
`subtotal_cents > 5000`, so a customer spending exactly $50 pays $4.99.
The fix changes `>` to `>=`.

| pytest JUnit report | Checkout code | Tests run | Outcome |
| --- | --- | --- | --- |
| [before.xml](before.xml) | Original | $40, $50, $60 | Only $50 fails |
| [after.xml](after.xml) | Fixed | $40, $50, $60 | 3 passed |
| [partial.xml](partial.xml) | Original | $40, $60 | 2 passed, $50 missing |
| [current.xml](current.xml) | Fixed | $40, $50, $60, $49.99 | 4 passed |

The missing test is `test_checkout::test_free_shipping_at_threshold`.
Its absence means the report cannot confirm the fix. The example deliberately
runs the partial suite against the original buggy function.

These reports come from a small fictional checkout, with real pytest runs.
From the repository root, regenerate them with the following command.

```sh
uv run --no-project --python 3.10 --with pytest==8.4.2 python examples/checkout/generate.py
```

Each run uses a fresh temporary directory. The generator checks pytest's
exit code, test IDs, and outcomes, then removes hostnames, timestamps,
and durations to keep the XML reproducible.
