import unittest
from test_phase37_reliability_concurrency import Phase37Concurrency
suite=unittest.TestSuite()
for _ in range(2): suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Phase37Concurrency))
result=unittest.TextTestRunner(verbosity=2).run(suite)
print(f"PHASE37_SUMMARY tests={result.testsRun} passed={result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped)} skipped={len(result.skipped)} failures={len(result.failures)} errors={len(result.errors)}")
raise SystemExit(0 if result.wasSuccessful() else 1)
