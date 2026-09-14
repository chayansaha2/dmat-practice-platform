# Latin Square Question Factory

Original Latin Square question generation system for the dMAT Practice Platform.

Supported grid sizes:
- 4x4
- 5x5
- 6x6
- 7x7

Difficulty:
- Easy
- Medium
- Hard

The factory uses:

Generate
  -> Validate complete Latin Square
  -> Remove cells
  -> Independent constraint solver
  -> Require exactly one solution
  -> Generate answer options
  -> Validate answer
  -> Validate difficulty
  -> Exact uniqueness
  -> Structural uniqueness
  -> Save verified question

The system does NOT copy official questions or diagrams.

Difficulty is controlled using:
- grid size
- number of missing cells
- missing-cell distribution
- puzzle density
- structural complexity

The factory first generates a 100-question prototype.
After QA passes, it can scale to 5,000+ questions.
