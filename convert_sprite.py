import pygame
import sys
import os

def convert_png_to_sprite_text(image_path, model_type='mantis'):
    """Loads a PNG image and converts it to a dot-and-digit text matrix matching the game color palette."""
    pygame.init()
    if not os.path.exists(image_path):
        print(f"Error: File not found at '{image_path}'")
        return

    try:
        surf = pygame.image.load(image_path)
    except Exception as e:
        print(f"Error: Could not load image: {e}")
        return

    w, h = surf.get_size()
    print(f"Loaded image '{image_path}' (Size: {w}x{h} pixels)")

    # Colors defined in config.py
    C_MANTIS = (57, 255, 20)
    C_SPIDER = (191, 0, 255)
    C_SCORPION = (255, 100, 60)
    C_ENEMY = (255, 40, 80)

    # Pick the primary color based on class/model
    if model_type == 'mantis':
        primary = C_MANTIS
        secondary = (30, 150, 30)
        accent = (255, 0, 255)
    elif model_type == 'spider':
        primary = C_SPIDER
        secondary = (100, 0, 150)
        accent = (255, 0, 0)
    elif model_type == 'scorpion':
        primary = C_SCORPION
        secondary = (150, 150, 0)
        accent = (255, 0, 0)
    else:  # enemy
        primary = C_ENEMY
        secondary = (150, 20, 40)
        accent = (255, 255, 0)

    white = (255, 255, 255)

    def color_dist(c1, c2):
        return ((c1[0]-c2[0])**2 + (c1[1]-c2[1])**2 + (c1[2]-c2[2])**2)**0.5

    lines = []
    for y in range(h):
        line_str = ""
        for x in range(w):
            color = surf.get_at((x, y))
            # Check transparency (alpha channel < 128 means transparent)
            if color[3] < 128:
                line_str += "."
                continue

            rgb = (color[0], color[1], color[2])

            # Calculate distance to palette colors
            d_white = color_dist(rgb, white)
            d_primary = color_dist(rgb, primary)
            d_secondary = color_dist(rgb, secondary)
            d_accent = color_dist(rgb, accent)

            min_d = min(d_white, d_primary, d_secondary, d_accent)

            if min_d == d_white:
                line_str += "4"
            elif min_d == d_primary:
                line_str += "1"
            elif min_d == d_secondary:
                line_str += "2"
            else:
                line_str += "3"
        lines.append(line_str)

    print("\n--- COPY AND PASTE THIS SPRITE CODE INTO config.py ---")
    print("[\n" + ",\n".join(f'    "{line}"' for line in lines) + "\n]")
    print("------------------------------------------------------")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python convert_sprite.py <path_to_your_image.png> [mantis/spider/scorpion/enemy]")
        print("Example: python convert_sprite.py my_mantis.png mantis")
    else:
        m_type = sys.argv[2] if len(sys.argv) > 2 else 'mantis'
        convert_png_to_sprite_text(sys.argv[1], m_type)
