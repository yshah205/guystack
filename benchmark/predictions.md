# Static pilot predictions before opening reference labels

This session inspected three small non-security-focused PRs from the public example set, selected after seeing titles and sizes. No candidate code was executed. These are review hypotheses, not reproduced failures.

- LANdalf #88, DeviceMonitoringService.cs lines 168–186. Cancellation is now passed to ping but the broad catch converts cancellation to false. The caller at lines 128–132 interprets that as offline, so shutdown can produce a false device state transition in memory.
- LANdalf #88, same file lines 176–180. Unsupported monitoring is reported as failed reachability, potentially marking healthy devices offline. This may have predated the change.
- aafactory-prototype #17, test_mock_chat.py lines 25–33. Patching the module loader leaves its previously imported local name unchanged. The real loader can run against missing fixtures.
- Same test lines 14–45. It calls a mock of the function under test and asserts outputs and history written by the mock itself. A broken real implementation can pass.
- Same test lines 8–45. The test clears shared history and leaves fake entries behind, affecting later tests.
- statswales-frontend #626, dataset-download.spec.ts lines 171–207. CSV assertions cover only the unfiltered raw consumer route. The changed pivot and publisher paths can regress while the new test stays green.
