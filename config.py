"""This is a config file for speedreader."""

# Avaliable colors (ANSI color sequences)
black = 30
red = 31
green = 32
brown = 33
blue = 34
purple = 35
cyan = 36
light_gray = 37

# -----------------------------------------------------------
# CONFIG STARTS HERE
# -----------------------------------------------------------

# Default text that is shown if provided text file or url could not be read
TXT = "This is a default text. Pass a valid filename for displaying a custom text."

# Show a countdown before displaying the text
TIMER = 3

# Speed in words per minute
SPEED = 500

# Maximum characters per line
# Word groups containing a stop or punctuation character will always be split
WPL = 1

# Maximuim characters per line
# Only applies to word groups, single words exceeding CPL are always displayed
# Takes precedence over WPL for any group of words
CPL = 25

# Avaliable colors are: black, red, greeen, brown, blue, purple, cyan, light_gray
# The color that highlights the optimal point
ORP_CHAR_COLOR = red

# Color, character and calibration for the marks
MARK_COLOR = red
MARK_SYMBOL = "|"
MARK_CALIBRATION = 0

# Font size when using GUI mode
FONT_SIZE = 42

# Log level
LOG_LEVEL = "INFO"

# -----------------------------------------------------------
# CONFIG ENDS HERE
# -----------------------------------------------------------
