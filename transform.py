import pygame
import sys
import re
import math
import random

# Initialize Pygame
pygame.init()

# Constants
GRID_SIZE = 10  # Size of each grid square in pixels
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
CONSOLE_HEIGHT = int(WINDOW_HEIGHT * 0.2)  # 20% of screen height
GRAPH_HEIGHT = WINDOW_HEIGHT - CONSOLE_HEIGHT  # 80% of screen height

BACKGROUND_COLOR = (0, 0, 0)  # Black
GRID_COLOR = (50, 50, 50)  # Grey
AXIS_COLOR = (100, 100, 100)  # Light grey for axes
CONSOLE_BG_COLOR = (30, 30, 30)  # Dark grey for console
CONSOLE_TEXT_COLOR = (255, 255, 255)  # White text
LINE_COLORS = [
    (255, 0, 0),    # Red
    (0, 255, 0),    # Green
    (0, 0, 255),    # Blue
    (255, 255, 0),  # Yellow
    (255, 0, 255),  # Magenta
    (0, 255, 255),  # Cyan
    (255, 128, 0),  # Orange
    (128, 0, 255),  # Purple
]
SELECTED_LINE_COLOR = (255, 255, 255)  # White for selected line
LINE_THICKNESS = 2
SELECTED_LINE_THICKNESS = 3
BALL_COLOR = (255, 255, 255)  # White ball
BALL_RADIUS = 5  # 10 pixel diameter = 5 pixel radius
BALL_SPEED = 0.1  # Slow pace in world units per frame
RING_INNER_RADIUS = 10  # 20 pixel inner diameter = 10 pixel inner radius
RING_OUTER_RADIUS = 15  # Outer radius for the ring
RING_COLOR = (255, 255, 0)  # Yellow ring
WIN_MESSAGE_DURATION = 120  # Frames to show win message (2 seconds at 60 FPS)

# Create the window
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Cartesian Plane with Line Manager")
font = pygame.font.Font(None, 24)
small_font = pygame.font.Font(None, 18)

# Store lines as dictionaries: {equation: str, func: callable, color: tuple, selected: bool}
lines = []
next_color_index = 0
selected_line_index = None
selected_shape_index = None
input_text = ""
input_active = False
editing_index = None
editing_shape_index = None  # Track if we're editing a shape

# Store shapes as dictionaries: {type: str, vertices: list of tuples, original_vertices: list, color: tuple, selected: bool}
shapes = []
next_shape_color_index = 0

# Ball state (position and velocity in world coordinates)
ball_pos = (0.0, 0.0)  # Start at origin
ball_velocity = (0.0, 0.0)  # Velocity vector in world coordinates

# Ring state (position in world coordinates)
ring_pos = (0.0, 0.0)  # Will be initialized at random grid point

# Game state
score = 0
win_message_timer = 0  # Timer for showing win message

def parse_equation(equation):
    """
    Parse an equation in the form y = ... (supports linear, polynomial, etc.)
    Returns a function f(x) that evaluates the equation, or None if invalid
    """
    equation = equation.strip()
    if not equation.lower().startswith('y'):
        return None
    
    # Extract the right side of the equation (after "y =")
    match = re.match(r'y\s*=\s*(.+)', equation, re.IGNORECASE)
    if not match:
        return None
    
    expression = match.group(1).strip()
    
    # Convert common notation to Python syntax
    # Replace ^ with ** for exponentiation
    expression = re.sub(r'\^', '**', expression)
    # Replace implicit multiplication like 2x with 2*x
    expression = re.sub(r'(\d+)([a-z])', r'\1*\2', expression, flags=re.IGNORECASE)
    expression = re.sub(r'([a-z])(\d+)', r'\1*\2', expression, flags=re.IGNORECASE)
    expression = re.sub(r'\)(\d+)', r')*\1', expression)
    expression = re.sub(r'(\d+)\(', r'\1*(', expression)
    # Replace x with the variable (we'll use x in the eval)
    # Make sure we only replace standalone 'x', not in function names
    expression = re.sub(r'\bx\b', 'x', expression)
    
    # Safe math functions namespace
    safe_dict = {
        'x': 0,  # placeholder
        'math': math,
        'sin': math.sin,
        'cos': math.cos,
        'tan': math.tan,
        'sqrt': math.sqrt,
        'exp': math.exp,
        'log': math.log,
        'log10': math.log10,
        'pi': math.pi,
        'e': math.e,
        'abs': abs,
        'pow': pow,
    }
    
    try:
        # Test if the expression is valid by evaluating it
        test_x = 1.0
        test_dict = safe_dict.copy()
        test_dict['x'] = test_x
        eval(expression, {"__builtins__": {}}, test_dict)
        
        # Create a function that evaluates the expression
        # Make a copy of the safe_dict for this function to avoid closure issues
        def func(x):
            try:
                func_dict = {
                    'x': x,
                    'math': math,
                    'sin': math.sin,
                    'cos': math.cos,
                    'tan': math.tan,
                    'sqrt': math.sqrt,
                    'exp': math.exp,
                    'log': math.log,
                    'log10': math.log10,
                    'pi': math.pi,
                    'e': math.e,
                    'abs': abs,
                    'pow': pow,
                }
                return eval(expression, {"__builtins__": {}}, func_dict)
            except (ZeroDivisionError, ValueError, OverflowError):
                return float('nan')
        
        return func
    except (SyntaxError, NameError, ValueError, TypeError):
        return None

def screen_to_world(x, y):
    """Convert screen coordinates to world coordinates"""
    center_x = WINDOW_WIDTH // 2
    center_y = GRAPH_HEIGHT // 2
    world_x = (x - center_x) / GRID_SIZE
    world_y = -(y - center_y) / GRID_SIZE
    return (world_x, world_y)

def world_to_screen(world_x, world_y):
    """Convert world coordinates to screen coordinates"""
    center_x = WINDOW_WIDTH // 2
    center_y = GRAPH_HEIGHT // 2
    screen_x = int(center_x + world_x * GRID_SIZE)
    screen_y = int(center_y - world_y * GRID_SIZE)
    return (screen_x, screen_y)

def draw_grid():
    """Draw a grid overlay with 10px spacing in the graph area"""
    # Draw vertical lines
    for x in range(0, WINDOW_WIDTH, GRID_SIZE):
        pygame.draw.line(screen, GRID_COLOR, (x, 0), (x, GRAPH_HEIGHT), 1)
    
    # Draw horizontal lines
    for y in range(0, GRAPH_HEIGHT, GRID_SIZE):
        pygame.draw.line(screen, GRID_COLOR, (0, y), (WINDOW_WIDTH, y), 1)

def draw_axes():
    """Draw x and y axes centered on the graph area"""
    center_x = WINDOW_WIDTH // 2
    center_y = GRAPH_HEIGHT // 2
    
    # Draw x-axis (horizontal line through center)
    pygame.draw.line(screen, AXIS_COLOR, (0, center_y), (WINDOW_WIDTH, center_y), 2)
    
    # Draw y-axis (vertical line through center)
    pygame.draw.line(screen, AXIS_COLOR, (center_x, 0), (center_x, GRAPH_HEIGHT), 2)

def draw_line(line_data):
    """Draw a curve/line on the graph using the function"""
    func = line_data['func']
    selected = line_data.get('selected', False)
    color = SELECTED_LINE_COLOR if selected else line_data['color']
    thickness = SELECTED_LINE_THICKNESS if selected else LINE_THICKNESS
    
    # Get boundaries in world coordinates
    center_x = WINDOW_WIDTH // 2
    center_y = GRAPH_HEIGHT // 2
    
    # Calculate world coordinate boundaries
    min_x_world = -center_x / GRID_SIZE
    max_x_world = center_x / GRID_SIZE
    min_y_world = -center_y / GRID_SIZE
    max_y_world = center_y / GRID_SIZE
    
    # Sample the function at many points to draw a smooth curve
    num_samples = WINDOW_WIDTH  # One sample per pixel for smooth curves
    points = []
    
    for i in range(num_samples):
        # Calculate x in world coordinates
        x_world = min_x_world + (max_x_world - min_x_world) * (i / (num_samples - 1))
        
        try:
            y_world = func(x_world)
            
            # Skip if NaN or infinite
            if math.isnan(y_world) or math.isinf(y_world):
                if points:  # If we have points, end the current segment
                    if len(points) > 1:
                        pygame.draw.lines(screen, color, False, points, thickness)
                    points = []
                continue
            
            # Only draw if within visible bounds (with some margin)
            if min_y_world - 10 <= y_world <= max_y_world + 10:
                x_screen, y_screen = world_to_screen(x_world, y_world)
                # Only add points that are within or near the visible area
                if -50 <= y_screen <= GRAPH_HEIGHT + 50:
                    points.append((x_screen, y_screen))
            else:
                # If outside bounds, end current segment
                if len(points) > 1:
                    pygame.draw.lines(screen, color, False, points, thickness)
                points = []
        except:
            # If evaluation fails, end current segment
            if len(points) > 1:
                pygame.draw.lines(screen, color, False, points, thickness)
            points = []
    
    # Draw remaining points
    if len(points) > 1:
        pygame.draw.lines(screen, color, False, points, thickness)

def is_point_on_line(mouse_x, mouse_y, func, threshold=5):
    """Check if a point is near a curve/line (within threshold pixels)"""
    if mouse_y < 0 or mouse_y > GRAPH_HEIGHT:
        return False
    
    try:
        world_x, world_y = screen_to_world(mouse_x, mouse_y)
        expected_y = func(world_x)
        
        if math.isnan(expected_y) or math.isinf(expected_y):
            return False
        
        distance = abs(world_y - expected_y) * GRID_SIZE
        return distance <= threshold
    except:
        return False

def initialize_ball():
    """Initialize or reset the ball at the origin with a random direction"""
    global ball_pos, ball_velocity
    
    ball_pos = (0.0, 0.0)
    
    # Random angle in radians (0 to 2*pi)
    angle = random.uniform(0, 2 * math.pi)
    
    # Set velocity based on angle and speed
    ball_velocity = (BALL_SPEED * math.cos(angle), BALL_SPEED * math.sin(angle))

def initialize_ring():
    """Initialize the ring at a random grid point"""
    global ring_pos
    
    center_x = WINDOW_WIDTH // 2
    center_y = GRAPH_HEIGHT // 2
    
    # Calculate world coordinate boundaries
    min_x_world = -center_x / GRID_SIZE
    max_x_world = center_x / GRID_SIZE
    min_y_world = -center_y / GRID_SIZE
    max_y_world = center_y / GRID_SIZE
    
    # Generate random grid-aligned coordinates
    # Grid points are at integer multiples of 1 in world coordinates
    # (since GRID_SIZE pixels = 1 world unit)
    num_grid_points_x = int(max_x_world - min_x_world)
    num_grid_points_y = int(max_y_world - min_y_world)
    
    # Pick a random grid point (excluding origin and edges for better visibility)
    grid_x = random.randint(-num_grid_points_x // 2 + 1, num_grid_points_x // 2 - 1)
    grid_y = random.randint(-num_grid_points_y // 2 + 1, num_grid_points_y // 2 - 1)
    
    # Ensure not at origin
    if grid_x == 0 and grid_y == 0:
        grid_x = random.choice([-1, 1])
        grid_y = random.choice([-1, 1])
    
    ring_pos = (float(grid_x), float(grid_y))

def check_ball_ring_collision():
    """Check if ball center enters the ring (within inner radius)"""
    ball_x, ball_y = ball_pos
    ring_x, ring_y = ring_pos
    
    # Calculate distance from ball center to ring center
    dx = ball_x - ring_x
    dy = ball_y - ring_y
    distance = math.sqrt(dx * dx + dy * dy)
    
    # Convert inner radius to world units
    ring_inner_radius_world = RING_INNER_RADIUS / GRID_SIZE
    
    # Ball enters ring if distance is less than inner radius
    return distance <= ring_inner_radius_world

def reset_game():
    """Reset game: clear lines, reset ball, move ring, increment score"""
    global lines, next_color_index, selected_line_index, editing_index
    global score, win_message_timer
    
    # Clear all lines
    lines = []
    next_color_index = 0
    selected_line_index = None
    editing_index = None
    
    # Reset ball
    initialize_ball()
    
    # Move ring to new location
    initialize_ring()
    
    # Increment score
    score += 1
    
    # Show win message
    win_message_timer = WIN_MESSAGE_DURATION

def get_line_normal_at_point(x_world, func, epsilon=0.01):
    """
    Calculate the normal vector to the line/curve at a given x coordinate.
    Returns (nx, ny) normal vector, or None if calculation fails.
    """
    try:
        y_world = func(x_world)
        if math.isnan(y_world) or math.isinf(y_world):
            return None
        
        # Calculate derivative (slope) numerically
        y1 = func(x_world - epsilon)
        y2 = func(x_world + epsilon)
        
        if math.isnan(y1) or math.isnan(y2) or math.isinf(y1) or math.isinf(y2):
            return None
        
        # Slope (dy/dx)
        slope = (y2 - y1) / (2 * epsilon)
        
        # Normal vector: perpendicular to tangent (1, slope)
        # Normal is (-slope, 1) normalized
        length = math.sqrt(slope * slope + 1)
        if length == 0:
            return None
        
        nx = -slope / length
        ny = 1.0 / length
        
        # Ensure normal points in the right direction (away from the ball's approach)
        return (nx, ny)
    except:
        return None

def find_closest_point_on_line(ball_x, ball_y, func, search_range=None):
    """
    Find the closest point on the line/curve to the ball center.
    Returns (line_x, line_y, distance) or None
    """
    if search_range is None:
        ball_radius_world = BALL_RADIUS / GRID_SIZE
        search_range = ball_radius_world * 3  # Search wider area
    
    try:
        min_distance = float('inf')
        closest_point = None
        closest_x = None
        
        # Sample many points along the line near the ball
        num_samples = 50
        for i in range(num_samples):
            test_x = ball_x - search_range + (2 * search_range * i / (num_samples - 1))
            test_y = func(test_x)
            
            if not (math.isnan(test_y) or math.isinf(test_y)):
                dx = ball_x - test_x
                dy = ball_y - test_y
                distance = math.sqrt(dx * dx + dy * dy)
                
                if distance < min_distance:
                    min_distance = distance
                    closest_point = (test_x, test_y)
                    closest_x = test_x
        return (closest_point, closest_x, min_distance)
    except:
        return None

def check_ball_line_collision(ball_x, ball_y, ball_vx, ball_vy, func):
    """
    Check if ball's edge collides with a line/curve.
    Checks multiple points around the ball's perimeter in the direction of movement.
    Returns collision info dict or None
    """
    ball_radius_world = BALL_RADIUS / GRID_SIZE
    
    try:
        # Find closest point on line to ball center
        result = find_closest_point_on_line(ball_x, ball_y, func)
        if result is None:
            return None
        
        (line_point, line_x, distance) = result
        
        # Check if ball edge is touching or intersecting the line
        if distance <= ball_radius_world:
            # Get normal vector at collision point
            normal = get_line_normal_at_point(line_x, func)
            if normal:
                # Ensure normal points away from ball center
                dx = ball_x - line_point[0]
                dy = ball_y - line_point[1]
                dot = dx * normal[0] + dy * normal[1]
                
                # If dot product is positive, ball is on wrong side, flip normal
                if dot > 0:
                    normal = (-normal[0], -normal[1])
                
                # Calculate collision point on ball's surface (edge touching line)
                # Move from line point towards ball center by ball radius
                collision_x = line_point[0] + normal[0] * ball_radius_world
                collision_y = line_point[1] + normal[1] * ball_radius_world
                
                # Only collide if ball is moving towards the line
                # Check if velocity has component towards the line
                vel_dot_normal = ball_vx * normal[0] + ball_vy * normal[1]
                if vel_dot_normal < 0:  # Moving towards line
                    return {
                        'collided': True,
                        'normal': normal,
                        'line_point': line_point,
                        'ball_edge_point': (collision_x, collision_y),
                        'distance': distance
                    }
    except:
        pass
    
    return None

def reflect_velocity(velocity, normal):
    """
    Reflect velocity vector off a surface with normal vector.
    Returns new velocity vector.
    """
    vx, vy = velocity
    nx, ny = normal
    
    # Calculate reflection: v_new = v - 2 * dot(v, n) * n
    dot_product = vx * nx + vy * ny
    new_vx = vx - 2 * dot_product * nx
    new_vy = vy - 2 * dot_product * ny
    
    return (new_vx, new_vy)

def update_ball():
    """Update ball position and handle collisions"""
    global ball_pos, ball_velocity
    
    ball_radius_world = BALL_RADIUS / GRID_SIZE
    current_x, current_y = ball_pos
    vx, vy = ball_velocity
    
    # Calculate next position
    next_x = current_x + vx
    next_y = current_y + vy
    
    # Check for collisions along the path (continuous collision detection)
    # Sample points along the movement path
    num_samples = 5
    collision_found = None
    
    for i in range(num_samples + 1):
        t = i / num_samples
        test_x = current_x + vx * t
        test_y = current_y + vy * t
        
        # Check collision at this point along path
        for line in lines:
            collision = check_ball_line_collision(test_x, test_y, vx, vy, line['func'])
            if collision:
                collision_found = collision
                # Stop at first collision
                next_x = test_x
                next_y = test_y
                break
        
        if collision_found:
            break
    
    # Handle collision
    if collision_found:
        # Reflect velocity
        ball_velocity = reflect_velocity(ball_velocity, collision_found['normal'])
        
        # Position ball so its edge is exactly on the line surface
        # Move ball center away from line by ball radius along normal
        ball_radius_world = BALL_RADIUS / GRID_SIZE
        next_x = collision_found['line_point'][0] + collision_found['normal'][0] * (ball_radius_world + 0.01)
        next_y = collision_found['line_point'][1] + collision_found['normal'][1] * (ball_radius_world + 0.01)
    
    # Check if ball hits graph boundary
    center_x = WINDOW_WIDTH // 2
    center_y = GRAPH_HEIGHT // 2
    min_x_world = -center_x / GRID_SIZE
    max_x_world = center_x / GRID_SIZE
    min_y_world = -center_y / GRID_SIZE
    max_y_world = center_y / GRID_SIZE
    
    # Check boundaries with ball radius consideration
    if (next_x - ball_radius_world < min_x_world or 
        next_x + ball_radius_world > max_x_world or 
        next_y - ball_radius_world < min_y_world or 
        next_y + ball_radius_world > max_y_world):
        # Reset ball to origin
        initialize_ball()
        return
    
    # Check for ring collision (win condition)
    if check_ball_ring_collision():
        reset_game()
        return
    
    # Update position
    ball_pos = (next_x, next_y)

def draw_ball():
    """Draw the ball on the screen"""
    x_screen, y_screen = world_to_screen(ball_pos[0], ball_pos[1])
    # Only draw if ball is in graph area
    if 0 <= y_screen <= GRAPH_HEIGHT:
        pygame.draw.circle(screen, BALL_COLOR, (x_screen, y_screen), BALL_RADIUS)

def draw_ring():
    """Draw the ring on the screen"""
    x_screen, y_screen = world_to_screen(ring_pos[0], ring_pos[1])
    
    # Only draw if ring is in graph area
    if 0 <= y_screen <= GRAPH_HEIGHT and 0 <= x_screen <= WINDOW_WIDTH:
        # Draw outer circle
        pygame.draw.circle(screen, RING_COLOR, (x_screen, y_screen), RING_OUTER_RADIUS)
        # Draw inner circle in background color to create ring effect
        pygame.draw.circle(screen, BACKGROUND_COLOR, (x_screen, y_screen), RING_INNER_RADIUS)

def draw_score():
    """Draw the score at the top of the screen"""
    score_text = f"Score: {score}"
    score_surface = font.render(score_text, True, CONSOLE_TEXT_COLOR)
    screen.blit(score_surface, (10, 10))

def draw_win_message():
    """Draw 'You Win!' message when player wins"""
    if win_message_timer > 0:
        win_text = "You Win!"
        # Use larger font for win message
        win_font = pygame.font.Font(None, 48)
        win_surface = win_font.render(win_text, True, (0, 255, 0))  # Green text
        
        # Center the message on screen
        text_rect = win_surface.get_rect(center=(WINDOW_WIDTH // 2, GRAPH_HEIGHT // 2))
        screen.blit(win_surface, text_rect)

def parse_shape_command(command_text):
    """
    Parse shape creation commands.
    Commands:
    - square x1 y1 x2 y2
    - rectangle x1 y1 x2 y2  
    - triangle x1 y1 x2 y2 x3 y3
    - trapezoid x1 y1 x2 y2 x3 y3 x4 y4
    Returns shape dict or None if invalid
    """
    command = command_text.strip().lower()
    parts = command.split()
    
    if len(parts) < 2:
        return None
    
    shape_type = parts[0]
    try:
        coords = [float(parts[i]) for i in range(1, len(parts))]
    except ValueError:
        return None
    
    if shape_type == "square":
        if len(coords) != 4:
            return None
        x1, y1, x2, y2 = coords
        # Calculate other two corners to form a square
        # Find the side length (use the smaller dimension)
        dx = abs(x2 - x1)
        dy = abs(y2 - y1)
        size = min(dx, dy)
        
        # Determine corners based on which corner is given
        if x2 >= x1:
            if y2 >= y1:
                vertices = [(x1, y1), (x1 + size, y1), (x1 + size, y1 + size), (x1, y1 + size)]
            else:
                vertices = [(x1, y1 - size), (x1 + size, y1 - size), (x1 + size, y1), (x1, y1)]
        else:
            if y2 >= y1:
                vertices = [(x1 - size, y1), (x1, y1), (x1, y1 + size), (x1 - size, y1 + size)]
            else:
                vertices = [(x1 - size, y1 - size), (x1, y1 - size), (x1, y1), (x1 - size, y1)]
        return {'type': 'square', 'vertices': vertices, 'original_vertices': vertices.copy(), 'selected': False}
    
    elif shape_type == "rectangle":
        if len(coords) != 4:
            return None
        x1, y1, x2, y2 = coords
        vertices = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
        return {'type': 'rectangle', 'vertices': vertices, 'original_vertices': vertices.copy(), 'selected': False}
    
    elif shape_type == "triangle":
        if len(coords) != 6:
            return None
        vertices = [(coords[0], coords[1]), (coords[2], coords[3]), (coords[4], coords[5])]
        return {'type': 'triangle', 'vertices': vertices, 'original_vertices': vertices.copy(), 'selected': False}
    
    elif shape_type == "trapezoid":
        if len(coords) != 8:
            return None
        vertices = [
            (coords[0], coords[1]), 
            (coords[2], coords[3]), 
            (coords[4], coords[5]), 
            (coords[6], coords[7])
        ]
        return {'type': 'trapezoid', 'vertices': vertices, 'original_vertices': vertices.copy(), 'selected': False}
    
    return None

def is_point_in_shape(mouse_x, mouse_y, shape_data):
    """Check if a point is inside a shape using ray casting algorithm"""
    world_x, world_y = screen_to_world(mouse_x, mouse_y)
    vertices = shape_data['vertices']
    
    if len(vertices) < 3:
        return False
    
    # Ray casting algorithm: count intersections with horizontal ray
    num_vertices = len(vertices)
    inside = False
    
    j = num_vertices - 1
    for i in range(num_vertices):
        xi, yi = vertices[i]
        xj, yj = vertices[j]
        
        if ((yi > world_y) != (yj > world_y)) and \
           (world_x < (xj - xi) * (world_y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    
    return inside

def draw_shape(shape_data):
    """Draw a shape on the graph"""
    vertices = shape_data['vertices']
    color = shape_data.get('color', LINE_COLORS[0])
    selected = shape_data.get('selected', False)
    
    # Use brighter color for selected shapes
    if selected:
        color = tuple(min(255, c + 50) for c in color)
    
    # Convert world coordinates to screen coordinates
    screen_points = []
    for vx, vy in vertices:
        sx, sy = world_to_screen(vx, vy)
        screen_points.append((sx, sy))
    
    # Draw filled polygon
    if len(screen_points) >= 3:
        pygame.draw.polygon(screen, color, screen_points)
        # Draw outline (thicker if selected)
        outline_color = SELECTED_LINE_COLOR if selected else (255, 255, 255)
        outline_thickness = 3 if selected else 2
        pygame.draw.polygon(screen, outline_color, screen_points, outline_thickness)

def translate_shape(shape, dx, dy):
    """Translate (move) a shape by dx, dy"""
    new_vertices = [(x + dx, y + dy) for x, y in shape['vertices']]
    shape['vertices'] = new_vertices

def rotate_shape(shape, angle_degrees, center_x=None, center_y=None):
    """Rotate a shape by angle_degrees around a center point (default: origin)"""
    if center_x is None:
        center_x = 0.0
    if center_y is None:
        center_y = 0.0
    
    angle_rad = math.radians(angle_degrees)
    cos_a = math.cos(angle_rad)
    sin_a = math.sin(angle_rad)
    
    new_vertices = []
    for x, y in shape['vertices']:
        # Translate to origin
        tx = x - center_x
        ty = y - center_y
        
        # Rotate
        rx = tx * cos_a - ty * sin_a
        ry = tx * sin_a + ty * cos_a
        
        # Translate back
        new_vertices.append((rx + center_x, ry + center_y))
    
    shape['vertices'] = new_vertices

def scale_shape(shape, sx, sy=None, center_x=None, center_y=None):
    """Scale a shape by sx (and sy if provided, otherwise use sx) around a center point (default: origin)"""
    if sy is None:
        sy = sx
    if center_x is None:
        center_x = 0.0
    if center_y is None:
        center_y = 0.0
    
    new_vertices = []
    for x, y in shape['vertices']:
        # Translate to origin
        tx = x - center_x
        ty = y - center_y
        
        # Scale
        sx_val = tx * sx
        sy_val = ty * sy
        
        # Translate back
        new_vertices.append((sx_val + center_x, sy_val + center_y))
    
    shape['vertices'] = new_vertices

def reflect_shape(shape, axis='x'):
    """Reflect a shape across an axis (x, y, or origin)"""
    new_vertices = []
    
    if axis.lower() == 'x':
        # Reflect across x-axis (y becomes -y)
        new_vertices = [(x, -y) for x, y in shape['vertices']]
    elif axis.lower() == 'y':
        # Reflect across y-axis (x becomes -x)
        new_vertices = [(-x, y) for x, y in shape['vertices']]
    elif axis.lower() == 'origin':
        # Reflect through origin (both x and y become negative)
        new_vertices = [(-x, -y) for x, y in shape['vertices']]
    else:
        return False
    
    shape['vertices'] = new_vertices
    return True

def parse_transform_command(command_text, default_index=None):
    """
    Parse shape transformation commands.
    Commands:
    - translate [<index>] <dx> <dy>
    - rotate [<index>] <angle_degrees> [center_x center_y]
    - scale [<index>] <sx> [sy] [center_x center_y]
    - reflect [<index>] <axis> (axis: x, y, or origin)
    If default_index is provided and first part is not a number, index is optional.
    Returns (command_type, index, args) or None if invalid
    """
    command = command_text.strip().lower()
    parts = command.split()
    
    if len(parts) < 2:
        return None
    
    transform_type = parts[0]
    
    # Try to determine if first part is an index or a parameter
    # If we have a default_index (editing a shape), prefer that and check if first part is numeric
    if default_index is not None:
        # We're editing a shape - check if first part is numeric (parameter) or non-numeric (would be invalid)
        try:
            # Try to parse as float - if it works, it's a parameter, not an index
            float(parts[1])
            # It's a numeric parameter, so use default_index
            index = default_index
            args_start = 1
        except (ValueError, IndexError):
            # Not numeric, might be trying to specify index explicitly
            # But since we're editing, just use default
            index = default_index
            args_start = 1
    else:
        # No default index - try parsing first part as integer (index)
        try:
            index = int(parts[1])
            args_start = 2
        except (ValueError, IndexError):
            return None
    
    try:
        if transform_type == "reflect":
            # For reflect, the "args" is just the axis name
            if len(parts) == args_start + 1:
                axis = parts[args_start].lower()
                if axis in ['x', 'y', 'origin']:
                    return ('reflect', index, {'axis': axis})
            return None
        else:
            # For other commands, parse numeric arguments
            args = [float(parts[i]) for i in range(args_start, len(parts))]
    except (ValueError, IndexError):
        return None
    
    if transform_type == "translate":
        if len(args) != 2:
            return None
        return ('translate', index, {'dx': args[0], 'dy': args[1]})
    
    elif transform_type == "rotate":
        if len(args) == 1:
            return ('rotate', index, {'angle': args[0], 'center_x': None, 'center_y': None})
        elif len(args) == 3:
            return ('rotate', index, {'angle': args[0], 'center_x': args[1], 'center_y': args[2]})
        else:
            return None
    
    elif transform_type == "scale":
        if len(args) == 1:
            return ('scale', index, {'sx': args[0], 'sy': None, 'center_x': None, 'center_y': None})
        elif len(args) == 2:
            return ('scale', index, {'sx': args[0], 'sy': args[1], 'center_x': None, 'center_y': None})
        elif len(args) == 3:
            return ('scale', index, {'sx': args[0], 'sy': args[0], 'center_x': args[1], 'center_y': args[2]})
        elif len(args) == 4:
            return ('scale', index, {'sx': args[0], 'sy': args[1], 'center_x': args[2], 'center_y': args[3]})
        else:
            return None
    
    elif transform_type == "reflect":
        if len(parts) == 3:
            axis = parts[2].lower()
            if axis in ['x', 'y', 'origin']:
                return ('reflect', index, {'axis': axis})
        return None
    
    return None

def draw_console():
    """Draw the console UI at the bottom 20% of the screen"""
    console_y = GRAPH_HEIGHT
    
    # Draw console background
    pygame.draw.rect(screen, CONSOLE_BG_COLOR, (0, console_y, WINDOW_WIDTH, CONSOLE_HEIGHT))
    pygame.draw.line(screen, AXIS_COLOR, (0, console_y), (WINDOW_WIDTH, console_y), 2)
    
    # Draw input area
    input_y = console_y + 10
    pygame.draw.rect(screen, (50, 50, 50), (10, input_y, WINDOW_WIDTH - 20, 30))
    pygame.draw.rect(screen, (100, 100, 100) if input_active else (70, 70, 70), 
                     (10, input_y, WINDOW_WIDTH - 20, 30), 2)
    
    # Draw input text
    if editing_shape_index is not None:
        prompt = f"Edit shape {editing_shape_index} (transform command): "
    elif editing_index is not None:
        prompt = f"Edit line {editing_index}: "
    else:
        prompt = "Enter equation (y=mx+b) or command: "
    input_surface = font.render(prompt + input_text, True, CONSOLE_TEXT_COLOR)
    screen.blit(input_surface, (15, input_y + 5))
    
    # Draw line list
    list_y = input_y + 40
    header = font.render("Lines:", True, CONSOLE_TEXT_COLOR)
    screen.blit(header, (10, list_y))
    
    list_y += 25
    for i, line in enumerate(lines):
        y_offset = (i % 4) * 25  # 4 lines per row
        x_offset = (i // 4) * (WINDOW_WIDTH // 2)
        
        # Line number and equation
        line_text = f"{i}: {line['equation']}"
        color = SELECTED_LINE_COLOR if line.get('selected', False) else CONSOLE_TEXT_COLOR
        line_surface = small_font.render(line_text, True, color)
        screen.blit(line_surface, (10 + x_offset, list_y + y_offset))
    
    # Show selected line or shape
    if selected_line_index is not None and selected_line_index < len(lines):
        selected_line = lines[selected_line_index]
        selected_text = f"Selected Line: {selected_line['equation']}"
        selected_surface = font.render(selected_text, True, SELECTED_LINE_COLOR)
        screen.blit(selected_surface, (WINDOW_WIDTH // 2, input_y + 5))
    elif selected_shape_index is not None and selected_shape_index < len(shapes):
        selected_shape = shapes[selected_shape_index]
        selected_text = f"Selected Shape: {selected_shape['type']} #{selected_shape_index}"
        selected_surface = font.render(selected_text, True, SELECTED_LINE_COLOR)
        screen.blit(selected_surface, (WINDOW_WIDTH // 2, input_y + 5))
    
    # Draw shape list
    shape_list_y = list_y + 100  # Below line list
    if shapes:
        shape_header = font.render("Shapes:", True, CONSOLE_TEXT_COLOR)
        screen.blit(shape_header, (10, shape_list_y))
        shape_list_y += 25
        for i, shape in enumerate(shapes):
            y_offset = (i % 4) * 25
            x_offset = (i // 4) * (WINDOW_WIDTH // 2)
            shape_text = f"{i}: {shape['type']}"
            shape_surface = small_font.render(shape_text, True, shape['color'])
            screen.blit(shape_surface, (10 + x_offset, shape_list_y + y_offset))
    
    # Draw instructions
    instructions = "Commands: Enter=Add/Update | D=Delete | E=Edit | Shapes: square/rect/triangle/trapezoid | Transform: translate/rotate/scale/reflect <index> <args>"
    inst_surface = small_font.render(instructions, True, (150, 150, 150))
    screen.blit(inst_surface, (10, console_y + CONSOLE_HEIGHT - 20))

# Main game loop
def main():
    global input_text, input_active, editing_index, editing_shape_index, selected_line_index, selected_shape_index, next_color_index
    global ball_pos, ball_velocity, score, win_message_timer
    
    # Initialize ball at start
    initialize_ball()
    
    # Initialize ring at random grid point
    initialize_ring()
    
    clock = pygame.time.Clock()
    running = True
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_d:
                    # Delete selected line or handle D command in input
                    if selected_line_index is not None:
                        # Delete selected line directly
                        lines.pop(selected_line_index)
                        # Update editing_index if needed
                        if editing_index == selected_line_index:
                            editing_index = None
                            input_text = ""
                            input_active = False
                        elif editing_index is not None and editing_index > selected_line_index:
                            editing_index -= 1
                        selected_line_index = None
                        input_text = ""
                        input_active = False
                    elif input_active and input_text.strip().upper().startswith("D "):
                        # Delete by index from input - try to execute if we have a number
                        try:
                            index = int(input_text.strip()[2:])
                            if 0 <= index < len(lines):
                                lines.pop(index)
                                # Update selected_line_index if needed
                                if selected_line_index == index:
                                    selected_line_index = None
                                elif selected_line_index is not None and selected_line_index > index:
                                    selected_line_index -= 1
                                # Update editing_index if needed
                                if editing_index == index:
                                    editing_index = None
                                    input_text = ""
                                    input_active = False
                                elif editing_index is not None and editing_index > index:
                                    editing_index -= 1
                                input_text = ""
                                input_active = False
                        except ValueError:
                            # Still typing the index, allow it to continue - but don't add 'd' again
                            pass
                    elif not input_active or (input_active and not input_text.strip()):
                        # Start typing delete command (input is empty)
                        input_active = True
                        input_text = "D "
                    # Otherwise, if typing an equation, allow 'd' to be typed normally (handled in else clause)
                elif event.key == pygame.K_e:
                    # Edit selected line or shape, or handle E command in input
                    # If already editing a shape or line, allow 'e' to be typed normally
                    if editing_shape_index is not None or editing_index is not None:
                        # Already editing - type 'e' normally
                        if input_active:
                            input_text += event.unicode
                    elif selected_shape_index is not None:
                        # Edit selected shape - enter transformation mode
                        editing_shape_index = selected_shape_index
                        input_text = ""
                        input_active = True
                    elif selected_line_index is not None:
                        # Edit selected line directly
                        editing_index = selected_line_index
                        input_text = lines[selected_line_index]['equation']
                        input_active = True
                    elif input_active and input_text.strip().upper().startswith("E "):
                        # Edit by index from input - try to execute if we have a number
                        try:
                            index = int(input_text.strip()[2:])
                            if 0 <= index < len(lines):
                                editing_index = index
                                input_text = lines[index]['equation']
                                input_active = True
                        except ValueError:
                            # Still typing the index, allow it to continue - but don't add 'e' again
                            pass
                    elif not input_active:
                        # Start typing edit command when input is not active
                        input_active = True
                        input_text = "E "
                    elif input_active and not input_text.strip():
                        # Start typing edit command when input is active but empty
                        input_text = "E "
                    elif input_active:
                        # Input is active and has content - type 'e' normally
                        input_text += event.unicode
                elif event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                    # Handle Enter key
                    if input_text.strip():
                        cmd_text = input_text.strip()
                        cmd_upper = cmd_text.upper()
                        
                        if cmd_upper.startswith("D "):
                            # Delete command: D <index>
                            try:
                                index = int(cmd_text[2:])
                                if 0 <= index < len(lines):
                                    lines.pop(index)
                                    # Update selected_line_index if needed
                                    if selected_line_index == index:
                                        selected_line_index = None
                                    elif selected_line_index is not None and selected_line_index > index:
                                        selected_line_index -= 1
                                    # Update editing_index if needed
                                    if editing_index == index:
                                        editing_index = None
                                        input_text = ""
                                        input_active = False
                                    elif editing_index is not None and editing_index > index:
                                        editing_index -= 1
                                    input_text = ""
                                    input_active = False
                            except ValueError:
                                pass
                        elif cmd_upper.startswith("E "):
                            # Edit command: E <index>
                            try:
                                index = int(cmd_text[2:])
                                if 0 <= index < len(lines):
                                    editing_index = index
                                    input_text = lines[index]['equation']
                                    input_active = True
                            except ValueError:
                                pass
                        elif cmd_upper.startswith("TRANSLATE ") or cmd_upper.startswith("ROTATE ") or \
                             cmd_upper.startswith("SCALE ") or cmd_upper.startswith("REFLECT "):
                            # Shape transformation commands
                            # Pass editing_shape_index as default_index if we're editing a shape
                            default_idx = editing_shape_index if editing_shape_index is not None else None
                            transform_cmd = parse_transform_command(cmd_text, default_idx)
                            if transform_cmd:
                                cmd_type, shape_index, args = transform_cmd
                                
                                if 0 <= shape_index < len(shapes):
                                    shape = shapes[shape_index]
                                    if cmd_type == 'translate':
                                        translate_shape(shape, args['dx'], args['dy'])
                                    elif cmd_type == 'rotate':
                                        rotate_shape(shape, args['angle'], args['center_x'], args['center_y'])
                                    elif cmd_type == 'scale':
                                        scale_shape(shape, args['sx'], args['sy'], args['center_x'], args['center_y'])
                                    elif cmd_type == 'reflect':
                                        reflect_shape(shape, args['axis'])
                                    input_text = ""
                                    editing_shape_index = None
                                    input_active = False
                        elif cmd_upper.startswith("SQUARE ") or cmd_upper.startswith("RECTANGLE ") or \
                             cmd_upper.startswith("TRIANGLE ") or cmd_upper.startswith("TRAPEZOID "):
                            # Shape creation commands
                            shape = parse_shape_command(cmd_text)
                            if shape:
                                global next_shape_color_index
                                color = LINE_COLORS[next_shape_color_index % len(LINE_COLORS)]
                                next_shape_color_index += 1
                                shape['color'] = color
                                shapes.append(shape)
                                input_text = ""
                        elif editing_shape_index is not None:
                            # When editing a shape, transformation commands are handled above
                            # If we reach here, it's not a valid transformation command
                            input_text = ""
                            editing_shape_index = None
                            input_active = False
                        elif editing_index is not None:
                            # Update existing line
                            func = parse_equation(input_text)
                            if func:
                                lines[editing_index]['equation'] = input_text.strip()
                                lines[editing_index]['func'] = func
                                editing_index = None
                                input_text = ""
                                input_active = False
                        else:
                            # Try to parse as equation (line)
                            func = parse_equation(input_text)
                            if func:
                                color = LINE_COLORS[next_color_index % len(LINE_COLORS)]
                                next_color_index += 1
                                lines.append({
                                    'equation': input_text.strip(),
                                    'func': func,
                                    'color': color,
                                    'selected': False
                                })
                                input_text = ""
                elif event.key == pygame.K_BACKSPACE:
                    if input_active:
                        input_text = input_text[:-1]
                else:
                    # Add characters to input if it's active
                    # Note: D/E keys are handled above, so if we reach here, 
                    # they should be typed normally (not as commands)
                    if input_active:
                        input_text += event.unicode
            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    mouse_x, mouse_y = event.pos
                    
                    # Check if clicked in graph area
                    if mouse_y < GRAPH_HEIGHT:
                        # Deselect all lines and shapes
                        for line in lines:
                            line['selected'] = False
                        for shape in shapes:
                            shape['selected'] = False
                        selected_line_index = None
                        selected_shape_index = None
                        
                        # Check if clicked on any shape first (shapes are drawn before lines)
                        shape_clicked = False
                        for i in range(len(shapes) - 1, -1, -1):  # Check from back to front
                            shape = shapes[i]
                            if is_point_in_shape(mouse_x, mouse_y, shape):
                                shape['selected'] = True
                                selected_shape_index = i
                                shape_clicked = True
                                break
                        
                        # Only check lines if no shape was clicked
                        if not shape_clicked:
                            for i, line in enumerate(lines):
                                if is_point_on_line(mouse_x, mouse_y, line['func']):
                                    line['selected'] = True
                                    selected_line_index = i
                                    break
                    elif mouse_y >= GRAPH_HEIGHT + 10 and mouse_y <= GRAPH_HEIGHT + 40:
                        # Clicked in input area
                        input_active = True
                    else:
                        input_active = False
        
        # Update win message timer
        if win_message_timer > 0:
            win_message_timer -= 1
        
        # Fill background
        screen.fill(BACKGROUND_COLOR)
        
        # Draw score at top
        draw_score()
        
        # Draw grid (only in graph area)
        draw_grid()
        
        # Draw axes
        draw_axes()
        
        # Draw ring
        draw_ring()
        
        # Draw shapes
        for shape in shapes:
            draw_shape(shape)
        
        # Draw lines
        for line in lines:
            draw_line(line)
        
        # Update and draw ball
        update_ball()
        draw_ball()
        
        # Draw win message if active
        draw_win_message()
        
        # Draw console
        draw_console()
        
        # Update display
        pygame.display.flip()
        clock.tick(60)
    
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()

