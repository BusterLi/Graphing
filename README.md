# Graphing Calculator with Shape Transformations

An interactive graphing calculator built with pygame that supports:
- Drawing lines and curves using mathematical equations
- Creating and transforming geometric shapes (squares, rectangles, triangles, trapezoids)
- Interactive ball physics with collision detection
- Game mode with scoring system

## Features

### Line Graphing
- Enter equations in the form `y = mx + b` or `y = x^2`, etc.
- Supports linear and polynomial equations
- Click on lines to select and view their equations
- Edit and delete lines

### Shape Creation
- Create squares, rectangles, triangles, and trapezoids
- Define shapes by specifying vertices
- Click shapes to select them

### Shape Transformations
- **Translate**: Move shapes by dx, dy
- **Rotate**: Rotate shapes around a point (default: origin)
- **Scale**: Scale shapes uniformly or non-uniformly
- **Reflect**: Reflect shapes across x-axis, y-axis, or origin

### Game Mode
- Ball starts at origin and moves in random direction
- Ball bounces off lines and curves
- Collect rings to score points
- Draw lines to guide the ball to the ring

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python transform.py
```

### Commands

**Line Commands:**
- Enter equation: `y = 2x + 3`
- Delete line: `D` (when line selected) or `D <index>`
- Edit line: `E` (when line selected) or `E <index>`

**Shape Creation:**
- Square: `square x1 y1 x2 y2`
- Rectangle: `rectangle x1 y1 x2 y2`
- Triangle: `triangle x1 y1 x2 y2 x3 y3`
- Trapezoid: `trapezoid x1 y1 x2 y2 x3 y3 x4 y4`

**Shape Transformations:**
- Translate: `translate [<index>] <dx> <dy>` (index optional when editing)
- Rotate: `rotate [<index>] <angle> [center_x center_y]`
- Scale: `scale [<index>] <sx> [sy] [center_x center_y]`
- Reflect: `reflect [<index>] <axis>` (axis: x, y, or origin)

## Controls

- **Click**: Select lines or shapes
- **E**: Edit selected line or shape
- **D**: Delete selected line
- **Enter**: Execute command or add equation
- **ESC**: Exit

