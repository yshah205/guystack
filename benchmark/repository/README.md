# Requests repository pilot

Claude Sonnet edited disposable snapshots of [Requests issue 2317](https://github.com/psf/requests/issues/2317) from SWE-bench Verified. The baseline failed the bytes-method check. All three generated patches passed the bytes-method, string-method and POST body checks.

| Arm | Total reported tokens | Elapsed | Checks |
|---|---:|---:|---:|
| Baseline | 22,767 | 8.32 s | 3/3 |
| Compact | 29,493 | 6.83 s | 3/3 |
| Full | 32,629 | 8.24 s | 3/3 |

Compact used 9.6% fewer tokens than full and 29.5% more than baseline. Totals include Claude cache reads and creation. One case per arm with fixed order. The pilot used Claude's project-only settings from earlier baseline isolation testing. Full upstream tests and T3 handoffs remain unverified.

To replay, pass an extracted Verified JSON row for psf__requests-2317 and an output directory to run.py from the Guystack root. The runner allows up to twelve turns per arm. Check allowance, subscription authentication and billing before running. It downloads a public revision and tests in disposable directories. Existing result counters are in results.json.

The separate check_requests_headers.py for issue 1142 passes the upstream patch and rejects an edit that loses the empty POST header. Omit the data argument when exercising that version's empty-body behavior.
