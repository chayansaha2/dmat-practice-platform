# Figure Sequence Rule Specification

Each generated question must have one or more deterministic rules.

## 1. Position Rules

- Move left
- Move right
- Move up
- Move down
- Move diagonally
- Move toward center
- Move away from center
- Move around boundary

## 2. Rotation Rules

- Clockwise rotation
- Counter-clockwise rotation
- Fixed-angle rotation
- Alternating rotation
- Progressive rotation

## 3. Shape Rules

- Shape remains constant
- Shape changes
- Alternating shapes
- Cyclic shape sequence
- Progressive shape transformation

## 4. Size Rules

- Constant size
- Increasing size
- Decreasing size
- Alternating size
- Cyclic size changes

## 5. Colour Rules

- Constant colour
- Colour changes
- Alternating colours
- Cyclic colours
- Progressive colour sequence

## 6. Orientation Rules

- Horizontal → vertical
- Vertical → horizontal
- Alternating orientation
- Rotational orientation

## 7. Boundary Rules

- Stop at boundary
- Bounce from boundary
- Continue along boundary
- Reverse direction at boundary

## 8. Multi-Rule Patterns

A question may combine multiple independent rules.

Examples:

- Position + rotation
- Position + colour
- Rotation + size
- Shape + position
- Colour + orientation
- Position + rotation + colour
- Shape + size + movement

## 9. Difficulty

### Easy
One clear transformation.

### Medium
Two interacting transformations.

### Hard
Three or more interacting transformations,
alternating rules, progressive rules,
or less-obvious combinations.

## 10. Validation Requirements

Every generated sequence must:

1. Follow its declared rule exactly.
2. Have exactly one valid next figure.
3. Produce valid distractors.
4. Have a reproducible ground-truth answer.
5. Pass structural uniqueness checks.
6. Pass visual similarity checks.
7. Pass difficulty validation.

## 11. Originality

The system must generate its own:
- figures
- sequences
- rules
- answer options
- identifiers

It must not reproduce official dMAT questions,
diagrams, or copyrighted material.
