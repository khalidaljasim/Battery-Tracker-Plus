# Offline regression patches

Apply in filename order to a disposable copy of the private beta14-gap-work calendar candidate. Keep the snapshot unchanged. These changes have no effect on the installed integration.

```sh
for patch in "$PWD"/experimental/beta14_regressions/*.patch
do
    git -C ../recovery/stage apply "$patch" || exit 1
done
python -B -m pytest -q -p no:cacheprovider ../recovery/stage/validation
python -B audit/lifecycle_probe.py ../recovery/stage
```

Each patch was applied to a second copy and compared with the tested candidate. The optional cross-version check uses a temporary copy of experimental/advanced_candidate with its btr_dev Python modules overlaid by the staged advanced_toolkit modules. Run tests/test_manager.py, tests/test_skipped_history.py, tests/test_reconcile.py and tests/test_history_bounds.py there. Baseline 77 passed and six failures (three inherited twice) for the unsupported profile fixture, missing journey timestamps and crank call count. This is separate from staged validation.
