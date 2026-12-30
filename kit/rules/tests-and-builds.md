# Tests and builds

- **The failing test comes first** and fails for the right reason. The user's own words become the first test.
- **No test stays red,** and none is skipped without its reason. A test that waits, waits for a condition, never for a fixed time.
- **The quick check before the slow one:** what finds type errors in a minute runs before what builds for five.
- **While working, only the tests the change touches; the whole suite before it lands.** Another machine may run the long ones and its word may be enough to land; before a release all of them run
  where the product is built.
- **A speed claim comes from the old and the new way timed turn about in one run,** the middle of several, never from two separate runs.
- **One build at a time** on the machine, through the queue. Build folders are deleted in the turn their work is done.
- **A check is never loosened to pass.** A refusal that is wrong is a change to the check, with its test, agreed with the user.
