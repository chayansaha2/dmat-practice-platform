# Figure Sequence Engine

The Figure Sequence Engine generates original visual sequence questions
using deterministic rules.

## Core Components

### 1. Shapes
- Circle
- Square
- Triangle
- Rectangle
- Polygon
- Custom geometric shapes

### 2. Transformations
- Position movement
- Rotation
- Orientation
- Size
- Colour
- Shape change
- Multiple simultaneous transformations

### 3. Movement
- Horizontal
- Vertical
- Diagonal
- Progressive movement
- Boundary movement
- Boundary bounce

### 4. Pattern Complexity

Easy:
- One dominant rule

Medium:
- Two interacting rules

Hard:
- Multiple interacting rules
- Alternating transformations
- Progressive transformations

## Generation Pipeline

Rule Selection
→ Sequence Generation
→ Ground-Truth Answer
→ Distractor Generation
→ Structural Validation
→ Uniqueness Check
→ Difficulty Validation
→ Verified Question

## Important

The engine must never copy official dMAT questions,
official diagrams, or copyrighted visual material.
