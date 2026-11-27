#!/usr/bin/env python3
"""Magic Squares: a tkinter program that shows an odd-sized magic square being filled in, number by number.

Run with:  python magic_squares.py
(tkinter comes with Python on Windows and macOS. On Debian/Ubuntu Linux: sudo apt install python3-tk)

Choose the size of the square and how long to pause between numbers, then click "Fill Magic Square".
Click "Help" for a description of the method used.
"""
from __future__ import annotations

import sys
import tkinter as tk
import random
from collections.abc import Iterator
from tkinter import font as tkfont
from tkinter import messagebox, ttk
from typing import NamedTuple

APP_TITLE = "Magic Squares"

# The first of these that is installed is used for everything in the program.
FONT_PREFERENCES = ("Tahoma", "Helvetica Neue", "Arial", "Verdana", "DejaVu Sans", "Liberation Sans")
UI_FONT_POINTS = 10                  # the size of the text in the options and help windows
MIN_CELL_FONT_POINTS = 8             # the numbers in the square are as big as will fit, between these sizes
MAX_CELL_FONT_POINTS = 14
MIN_CELL_SIZE = 36                   # the smallest a cell of the square can be, in pixels
CELL_PADDING = 6                     # pixels of space between a number and the edges of its cell
WINDOW_MARGIN = 12                   # pixels between the square and the edge of its window
OPTIONS_POSITION = (40, 40)          # where the options window goes: pixels from the left and top of the screen
HELP_GAP = 10                        # pixels between the options window and the help window, to its right
SCREEN_ALLOWANCE = (40, 120)         # room to leave on a screen for window borders, title bar, taskbar or dock, menu bar

# The window showing the square is made at least wide enough for its title bar to show the whole title. Tk can't
# find out the title bar's font or the size of its buttons, so the title is measured in this font (as big as or
# bigger than title bars generally use), and this many pixels are added for the buttons and the space around the
# title. On Windows the title is at the left, with the close button at the right. On Linux and Mac it's centred,
# so it needs the room for buttons on both sides of it, even if they're only on one side.
TITLE_FONT_POINTS = 11
TITLE_ALLOWANCE = 90 if sys.platform == "win32" else 150

SIZES = list(range(3, 20, 2))        # the odd numbers 3 to 19, for the number of rows and columns
DELAYS = list(range(0, 11))          # 0 to 10 tenths of a second between numbers
DEFAULT_SIZE = 5
DEFAULT_DELAY = 1

NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
                "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
                "nineteen", "twenty"]

HELP_INTRO = [
	"This program displays the creation of odd number sized magic squares, using a simple standard algorithm. "
	"A magic square is an N × N board, with each square filled in with one of the numbers 1 to N², with each "
	"number used once and only once.",
	"In addition, the sums of the numbers in each row of the board, and in each "
	"column of the board, and the two main diagonals, must all be the same value. (According to Wikipedia, this "
	"definition is of a \"normal\" magic square.)",
	"To use the program, first select your desired choices for \"Number of rows and columns\" in the square, and "
	"\"Number of 10ths of a second between placing numbers\". Only odd numbers of rows and columns are offered as "
	"options, because the algorithm used by the program and described below only works for odd numbers. (There are "
	"ways to create magic squares of any size though, except for 2 x 2.) Then click the \"Fill Magic Square\" button.",
	"Here is one simple pattern the program can follow to fill in the numbers from 1 to N² in order. "
	"In practice, the program randomly chooses one of several variants of this pattern each time it fills a square, "
	"which can be reflections or rotations of the pattern below, but the basic idea is the same.",
]
HELP_BULLETS = [
	"Start with 1 in the centre column of the top row.",
	"In general, move one row up and one column to the right to place the next number in order.",
	"When the general move is not possible because it would move above the first row (but you are not in the last "
	"column), move to the bottom row in the next column to the right, and place the next number.",
	"When the general move is not possible because it would move to the right of the last column (but you are not "
	"in the top row), move to the first column in the next row above, and place the next number.",
	"When you are in the top right position, move to the position below it and place the next number.",
	"When you are trying to follow any other rule, but the cell you want to move into is already filled, move down "
	"one cell and place the next number.",
]


def close_button_only(win: tk.Tk | tk.Toplevel) -> None:
	"""Give a window that can't be resized only a close button on its title bar: no minimize or maximize button.
	Tk has no way to ask for that on every system, so it's done separately for each, and on Linux how the title
	bar looks is up to the window manager in the end. Call it before the window is first shown."""
	try:
		if sys.platform == "win32":
			import ctypes
			GWL_STYLE, WS_MINIMIZEBOX, WS_MAXIMIZEBOX = -16, 0x00020000, 0x00010000
			SWP_FRAMECHANGED_NOMOVE_NOSIZE_NOZORDER = 0x0020 | 0x0002 | 0x0001 | 0x0004
			user32 = ctypes.windll.user32
			win.update_idletasks()                      # the title bar's window only exists once Tk has shown it
			hwnd = user32.GetParent(win.winfo_id())
			style = user32.GetWindowLongW(hwnd, GWL_STYLE)
			user32.SetWindowLongW(hwnd, GWL_STYLE, style & ~(WS_MINIMIZEBOX | WS_MAXIMIZEBOX))
			user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, SWP_FRAMECHANGED_NOMOVE_NOSIZE_NOZORDER)
		elif sys.platform == "darwin":
			win.tk.call("::tk::unsupported::MacWindowStyle", "style", win._w, "document", "closeBox")
		else:
			# X11: the "Motif" window manager hints, which most Linux window managers follow, saying the window can
			# only be moved and closed. Tk can't set them itself, so it's done through the X library directly.
			import ctypes
			import ctypes.util
			MWM_HINTS_FUNCTIONS, MWM_FUNC_MOVE, MWM_FUNC_CLOSE = 1, 4, 32
			x11 = ctypes.cdll.LoadLibrary(ctypes.util.find_library("X11") or "libX11.so.6")
			x11.XOpenDisplay.restype = ctypes.c_void_p
			x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
			x11.XInternAtom.restype = ctypes.c_ulong
			x11.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
			x11.XChangeProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong,
			                                ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
			x11.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
			x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
			x11.XQueryTree.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong),
			                           ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_void_p),
			                           ctypes.POINTER(ctypes.c_uint)]
			x11.XFree.argtypes = [ctypes.c_void_p]
			# Tk only makes the window the window manager looks after (the one holding Tk's window) when the window
			# is first shown, so the hints go on once it has been; window managers notice them changing
			win.update_idletasks()
			display = x11.XOpenDisplay(win.winfo_screen().encode())
			if not display:
				return
			try:
				root_id, parent_id, children = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.c_void_p()
				count = ctypes.c_uint()
				if x11.XQueryTree(display, win.winfo_id(), ctypes.byref(root_id), ctypes.byref(parent_id),
				                  ctypes.byref(children), ctypes.byref(count)):
					if children:
						x11.XFree(children)
					if parent_id.value and parent_id.value != root_id.value:
						atom = x11.XInternAtom(display, b"_MOTIF_WM_HINTS", False)
						hints = (ctypes.c_ulong * 5)(MWM_HINTS_FUNCTIONS, MWM_FUNC_MOVE | MWM_FUNC_CLOSE, 0, 0, 0)
						x11.XChangeProperty(display, parent_id.value, atom, atom, 32, 0,
						                    ctypes.cast(hints, ctypes.c_void_p), 5)
						x11.XSync(display, False)
			finally:
				x11.XCloseDisplay(display)
	except (tk.TclError, AttributeError, OSError, ValueError):
		pass                                            # not possible here: keep the usual title bar


def points(size: int) -> int:
	"""A font size, in the points Tk wants, that looks as big as that many points does on Windows and Linux.
	(Tk on a Mac counts 72 pixels to the inch rather than 96, so everything looks a quarter smaller there.)"""
	return round(size * 4 / 3) if sys.platform == "darwin" else size


# ---------------------------------------------------------------------------
# The magic square (no tkinter in this part)
# ---------------------------------------------------------------------------

class NoValidMove(Exception):
	"""There's nowhere to put a number without overwriting a number already placed."""

	def __init__(self, number: int):
		super().__init__(number)
		self.number = number


def next_position(grid: list[list[int]], variant: dict[str, int], row: int, col: int) -> tuple[int, int] | None:
	"""Where the next number goes, following the rules in the help text, when the last one was put at row, col
	(rows and columns number from 0, and grid holds 0 in each square not filled yet). None if there's no valid place."""
	n = len(grid)
	if (row + variant["moveRow"]) in (-1, n) and (col + variant["moveCol"]) in (-1, n):  # in a corner that you cannot 
		new_row, new_col = (row + variant["blockedMoveRow"]), (col + variant["blockedMoveCol"])
	else:
		new_row, new_col = (row + variant["moveRow"]) % n, (col + variant["moveCol"]) % n     # wrapping round the edges (but not the corner)
		if grid[new_row][new_col]:
			new_row, new_col = (row + variant["blockedMoveRow"]), (col + variant["blockedMoveCol"]) # already filled
	if new_row >= n or new_row < 0 or new_col >= n or new_col < 0 or grid[new_row][new_col]:
		return None
	return new_row, new_col


def magic_moves(n: int) -> Iterator[tuple[int, int, int]]:
	"""The (number, row, column) for each of the numbers from 1 to n squared, in order. Raise NoValidMove if the
	rules run out of valid places before then."""
	grid = [[0] * n for _ in range(n)]
	variants = [
		# for startRow and startCol, 0 means the first row or column (it's 0-based!), 1 means the
		# middle one (N // 2), 2 means the last one (N - 1). All other values mean themselves.

		# start at top row centre, standard move is up and right
		{ "startRow": 0, "startCol": 1, "moveRow": -1, "moveCol": 1,
		  "blockedMoveRow": 1, "blockedMoveCol": 0 },

		# start at top row centre, standard move is up and left
		{ "startRow": 0, "startCol": 1, "moveRow": -1, "moveCol": -1, 
		  "blockedMoveRow": 1, "blockedMoveCol": 0},

		# start at right column, centre row, standard move is down and right
		{ "startRow": 1, "startCol": 2, "moveRow": 1, "moveCol": 1, 
	  	  "blockedMoveRow": 0, "blockedMoveCol": -1},

		# start at right column, centre row, standard move is up and right
		{ "startRow": 1, "startCol": 2, "moveRow": -1, "moveCol": 1, 
		  "blockedMoveRow": 0, "blockedMoveCol": -1},

		# start at bottom row, center column, standard move is down and left
		{ "startRow": 2, "startCol": 1, "moveRow": 1, "moveCol": -1, 
		  "blockedMoveRow": -1, "blockedMoveCol": 0},

		# start at bottom row, center column, standard move is down and right
		{ "startRow": 2, "startCol": 1, "moveRow": 1, "moveCol": 1, 
		  "blockedMoveRow": -1, "blockedMoveCol": 0},

		# start at left column, centre row, standard move is up and left
		{ "startRow": 1, "startCol": 0, "moveRow": -1, "moveCol": -1, 
		  "blockedMoveRow": 0, "blockedMoveCol": 1},

		# start at left column, centre row, standard move is down and left
		{ "startRow": 1, "startCol": 0, "moveRow": 1, "moveCol": -1, 
		  "blockedMoveRow": 0, "blockedMoveCol": 1}
	]
	variant = random.choice(variants)
	row = (variant["startRow"] if variant["startRow"] == 0 else 
		  n // 2 if variant["startRow"] == 1 else n - 1)
	col = (variant["startCol"] if variant["startCol"] == 0 else 
		  n // 2 if variant["startCol"] == 1 else n - 1)
	for number in range(1, n * n + 1):
		if number > 1:
			place = next_position(grid, variant, row, col)
			if place is None:
				raise NoValidMove(number)
			row, col = place
		grid[row][col] = number
		yield number, row, col


def magic_sum(values: list[list[int]]) -> int | None:
	"""The sum that every row, every column and both main diagonals add up to, or None if they're not all the same."""
	n = len(values)
	sums = [sum(row) for row in values]
	sums += [sum(column) for column in zip(*values)]
	sums.append(sum(values[i][i] for i in range(n)))
	sums.append(sum(values[i][n - 1 - i] for i in range(n)))
	return sums[0] if len(set(sums)) == 1 else None


def long_time_warning(n: int, tenths: int) -> str | None:
	"""The question to ask before starting a fill that would take over a minute, or None if it won't."""
	total_tenths = n * n * tenths
	if total_tenths <= 600:
		return None
	minutes = total_tenths // 600                       # rounded down
	word = NUMBER_WORDS[minutes] if minutes < len(NUMBER_WORDS) else str(minutes)
	return (f"With these settings, filling the magic square will take over {word} minute{'s' if minutes != 1 else ''}. "
	        "Do you want to proceed?")


# ---------------------------------------------------------------------------
# The windows
# ---------------------------------------------------------------------------

class Layout(NamedTuple):
	"""The size of everything in the window showing an n x n square."""
	font_points: int      # size of the numbers
	cell: int             # width and height of a cell, in pixels
	width: int            # width of the window: the square's, or more if the title needs it
	height: int           # height of the window

	def square_left(self, n: int) -> int:
		"""Where the square starts across the window, so that it's centred."""
		return (self.width - n * self.cell) // 2


def title_width(root: tk.Tk, family: str) -> int:
	"""How wide (in pixels) a window needs to be for its title bar to show the whole of APP_TITLE."""
	font = tkfont.Font(root=root, family=family, size=points(TITLE_FONT_POINTS), weight="bold")
	scale = max(1.0, root.winfo_fpixels("1i") / 96)    # the title bar's buttons are bigger on a high-DPI screen
	return font.measure(APP_TITLE) + round(TITLE_ALLOWANCE * scale)


def choose_layout(root: tk.Tk, family: str, n: int) -> Layout | None:
	"""The biggest numbers (between the limits) whose square fits on the screen, with a bit of space around it.
	Cells are made at least MIN_CELL_SIZE across if the screen has room for that (so a 3 x 3 square isn't tiny),
	or just big enough for the numbers if not. None if even the smallest numbers don't fit. The window is made
	wider than the square if that's needed to show the whole title."""
	available_width = root.winfo_screenwidth() - SCREEN_ALLOWANCE[0]
	available_height = root.winfo_screenheight() - SCREEN_ALLOWANCE[1]
	min_width = title_width(root, family)
	digits = len(str(n * n))
	for size in range(MAX_CELL_FONT_POINTS, MIN_CELL_FONT_POINTS - 1, -1):
		font = tkfont.Font(root=root, family=family, size=points(size))
		needed = max(font.measure("0" * digits), font.metrics("linespace")) + 2 * CELL_PADDING
		for cell in dict.fromkeys((max(needed, MIN_CELL_SIZE), needed)):      # roomiest first
			height = n * cell + 2 * WINDOW_MARGIN
			width = max(height, min_width)
			if width <= available_width and height <= available_height:
				return Layout(size, cell, width, height)
	return None


class FillWindow:
	"""The window that shows the square, and fills it in a number at a time without ever blocking the program. The
	options window can still be used while it's showing; filling another square replaces it."""

	def __init__(self, app: App, n: int, tenths: int, layout: Layout):
		self.app = app
		self.n = n
		self.delay_ms = tenths * 100
		self.layout = layout
		self.values = [[0] * n for _ in range(n)]
		self.moves = magic_moves(n)
		self.job: str | None = None                      # the pending timer for placing the next number

		root = app.root
		self.win = win = tk.Toplevel(root)
		win.title(APP_TITLE)
		win.resizable(False, False)
		# not "transient" (tied to the options window), so that clicking either window brings it to the front
		self.cell_font = tkfont.Font(root=root, family=app.family, size=points(layout.font_points))
		self.left = layout.square_left(n)               # where the square starts across the window
		self.canvas = tk.Canvas(win, width=layout.width, height=layout.height, highlightthickness=0, bg="white")
		self.canvas.pack()
		x = max(0, (root.winfo_screenwidth() - layout.width) // 2)
		y = max(0, (root.winfo_screenheight() - layout.height) // 2 - 20)
		win.geometry(f"{layout.width}x{layout.height}+{x}+{y}")
		win.bind("<Destroy>", self.on_destroy)
		win.bind("<Escape>", lambda event: win.destroy())
		self.draw_grid()
		close_button_only(win)

	def draw_grid(self) -> None:
		cell, n = self.layout.cell, self.n
		left, top = self.left, WINDOW_MARGIN
		right, bottom = left + n * cell, top + n * cell
		for i in range(1, n):
			self.canvas.create_line(left + i * cell, top, left + i * cell, bottom, fill="#808080")
			self.canvas.create_line(left, top + i * cell, right, top + i * cell, fill="#808080")
		self.canvas.create_rectangle(left, top, right, bottom, outline="black", width=2)

	def start(self) -> None:
		"""Start filling the square in the background. This returns straight away, so the options window can be
		used while it fills."""
		self.win.focus_set()                             # so the keyboard (Escape) goes to this window
		self.job = self.win.after(0, self.step)

	def close(self) -> None:
		if self.win.winfo_exists():
			self.win.destroy()                          # on_destroy stops the filling if it hasn't finished

	def on_destroy(self, event: tk.Event) -> None:
		if event.widget is self.win and self.job is not None:
			self.win.after_cancel(self.job)             # the window was closed before the filling finished
			self.job = None

	def step(self) -> None:
		"""Put the next number in its square, then arrange for the one after that (or the check at the end)."""
		self.job = None
		try:
			number, row, col = next(self.moves)
		except NoValidMove as e:
			messagebox.showerror(APP_TITLE, f"Something went wrong! There is no valid move for the number {e.number} "
			                     "that doesn't overwrite a number already placed.", parent=self.win)
			return
		self.values[row][col] = number
		cell = self.layout.cell
		self.canvas.create_text(self.left + col * cell + cell / 2, WINDOW_MARGIN + row * cell + cell / 2,
		                        text=str(number), font=self.cell_font)
		if number == self.n * self.n:
			self.finish()
		else:
			self.job = self.win.after(self.delay_ms, self.step)

	def finish(self) -> None:
		"""All the numbers are in: check that every row, column and main diagonal adds up to the same number."""
		total = magic_sum(self.values)
		if total is None:
			messagebox.showerror(APP_TITLE, "Something went wrong! Not all of the rows, columns and main diagonals "
			                     "add up to the same number!", parent=self.win)
		else:
			messagebox.showinfo(APP_TITLE, "Success: all rows, columns and diagonals add up to the same number, "
			                    f"{total}.", parent=self.win)


class App:
	def __init__(self) -> None:
		self.root = root = tk.Tk()
		root.title(APP_TITLE)
		root.resizable(False, False)
		self.help_window: tk.Toplevel | None = None
		self.fill_window: FillWindow | None = None      # the window showing the square, if there's been one

		# everything is in the same font: the first of the preferred ones that's installed
		families = set(tkfont.families(root))
		self.family = next((name for name in FONT_PREFERENCES if name in families),
		                   tkfont.nametofont("TkDefaultFont", root=root).actual("family"))
		for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkCaptionFont"):
			tkfont.nametofont(name, root=root).configure(family=self.family, size=points(UI_FONT_POINTS))
		self.font = tkfont.Font(root=root, family=self.family, size=points(UI_FONT_POINTS))
		style = ttk.Style(root)
		for name in ("TLabel", "TButton", "TCombobox"):
			style.configure(name, font=self.font)

		frame = ttk.Frame(root, padding=14)
		frame.grid()
		self.size_var = tk.StringVar(value=str(DEFAULT_SIZE))
		self.delay_var = tk.StringVar(value=str(DEFAULT_DELAY))
		rows = [("Number of rows and columns", self.size_var, SIZES),
		        ("Number of 10ths of a second between placing numbers", self.delay_var, DELAYS)]
		for row, (text, variable, values) in enumerate(rows):
			ttk.Label(frame, text=text).grid(row=row, column=0, sticky="w", padx=(0, 14), pady=(0, 8))
			box = ttk.Combobox(frame, textvariable=variable, values=[str(v) for v in values], state="readonly",
			                   width=5, font=self.font)
			box.grid(row=row, column=1, sticky="w", pady=(0, 8))
			box.bind("<<ComboboxSelected>>", lambda event: event.widget.selection_clear())
		buttons = ttk.Frame(frame)
		buttons.grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
		self.fill_button = ttk.Button(buttons, text="Fill Magic Square", command=self.fill, underline=0,
		                              default="active")      # the default button: Enter presses it
		self.fill_button.pack(side="left")
		self.help_button = ttk.Button(buttons, text="Help", command=self.show_help, underline=0)
		self.help_button.pack(side="left", padx=(10, 0))

		# the underlined first letter of each button presses it: Alt+letter on Windows and Linux, Command+letter on a Mac
		modifier = "Command" if sys.platform == "darwin" else "Alt"
		for button in (self.fill_button, self.help_button):
			letter = button.cget("text")[0].lower()
			for key in (letter, letter.upper()):            # with or without Shift or Caps Lock
				root.bind(f"<{modifier}-{key}>", lambda event, b=button: b.invoke())
		if sys.platform == "darwin":
			# Option+letter too, as that's the Alt key on a Windows keyboard used with a Mac
			root.bind("<Option-KeyPress>", self.on_option_key)
		for key in ("<Return>", "<KP_Enter>"):
			root.bind(key, self.on_enter)
		root.geometry(f"+{OPTIONS_POSITION[0]}+{OPTIONS_POSITION[1]}")
		close_button_only(root)

		# How far the inside of a window is from the top left of its frame (its title bar and edges), for placing
		# the help window. Tk can usually find this out, but on some Linux systems it can't, so it's also worked
		# out from where the options window ends up compared to where it was put. The window manager may take a
		# moment to put it there, so this watches it for the first second (too soon for anyone to have moved it).
		self.frame_offset = (0, 0)
		watch = root.bind("<Configure>", self.measure_frame, add="+")
		root.after(1000, lambda: root.unbind("<Configure>", watch))

	def measure_frame(self, event: tk.Event) -> None:
		if event.widget is self.root:
			self.frame_offset = (min(max(self.root.winfo_rootx() - OPTIONS_POSITION[0], 0), 50),
			                     min(max(self.root.winfo_rooty() - OPTIONS_POSITION[1], 0), 80))

	# What Option+F and Option+H type on a Mac (with a US or UK layout), in case Tk reports that rather than the letter
	OPTION_CHARACTERS = {"ƒ": "f", "˙": "h", "Ï": "f", "Ó": "h"}

	def on_option_key(self, event: tk.Event) -> None:
		"""On a Mac, press the button whose underlined letter was typed with Option held down."""
		key = event.keysym.lower() if len(event.keysym) == 1 else self.OPTION_CHARACTERS.get(event.char, "")
		for button in (self.fill_button, self.help_button):
			if key and key == button.cget("text")[0].lower():
				button.invoke()

	def on_enter(self, event: tk.Event) -> None:
		"""Enter presses the button that has the keyboard focus, if one does, or else the default button."""
		focused = self.root.focus_get()
		(focused if isinstance(focused, ttk.Button) else self.fill_button).invoke()

	def run(self) -> None:
		self.root.mainloop()

	def fill(self) -> None:
		"""Check that the square will fit on the screen, and that the person is OK with how long it will take
		if that's over a minute, then show the window and fill it in."""
		n = int(self.size_var.get())
		tenths = int(self.delay_var.get())
		layout = choose_layout(self.root, self.family, n)
		if layout is None:
			messagebox.showerror(APP_TITLE, f"A magic square with {n} rows and columns is too big to fit on your "
			                     "screen, so it can't be displayed. Try a smaller number of rows and columns.",
			                     parent=self.root)
			return
		warning = long_time_warning(n, tenths)
		if warning is not None and not messagebox.askyesno(APP_TITLE, warning, parent=self.root):
			return
		if self.fill_window is not None:
			self.fill_window.close()                    # the new square replaces the old one
		self.fill_window = FillWindow(self, n, tenths, layout)
		self.fill_window.start()

	def show_help(self) -> None:
		if self.help_window is not None and self.help_window.winfo_exists():
			self.help_window.lift()                     # already showing
			return
		self.help_window = win = tk.Toplevel(self.root)
		win.withdraw()                                  # hidden until it's in place (see place_help)
		win.title(APP_TITLE)
		win.bind("<Escape>", lambda event: win.destroy())
		scrollbar = ttk.Scrollbar(win, orient="vertical")
		text = tk.Text(win, wrap="word", width=62, height=20, padx=12, pady=10, font=self.font, relief="flat",
		               highlightthickness=0, yscrollcommand=scrollbar.set, cursor="arrow")
		scrollbar.configure(command=text.yview)
		scrollbar.pack(side="right", fill="y")
		text.pack(side="left", fill="both", expand=True)

		# a bullet, then a tab to where the text starts, with the same left margin for the lines that wrap, so
		# wrapped lines line up with the first one rather than going back under the bullet
		bullet_x = 8
		text_x = bullet_x + self.font.measure("•") + 14
		text.tag_configure("paragraph", spacing3=10)
		text.tag_configure("bullet", lmargin1=bullet_x, lmargin2=text_x, tabs=(text_x,), spacing3=8)
		for paragraph in HELP_INTRO:
			text.insert("end", paragraph + "\n", "paragraph")
		for bullet in HELP_BULLETS:
			text.insert("end", "•\t" + bullet + "\n", "bullet")
		text.configure(state="disabled")                # read-only
		text.focus_set()
		self.place_help(win)

	def place_help(self, win: tk.Toplevel) -> None:
		"""Put the help window just to the right of the options window, level with its top, but moved left if
		that would put any of it off the right of the screen. Then show it. (Some Linux window managers ignore
		a window being moved once it's showing, so it's kept hidden until then.)"""
		root = self.root
		win.update_idletasks()                          # so the window sizes are known
		if (root.winfo_rootx(), root.winfo_rooty()) != (root.winfo_x(), root.winfo_y()):
			dx, dy = root.winfo_rootx() - root.winfo_x(), root.winfo_rooty() - root.winfo_y()    # Tk knows the frame
		else:
			dx, dy = self.frame_offset
		frame_right = root.winfo_rootx() + root.winfo_width() + dx      # the edges are the same width each side
		frame_top = root.winfo_rooty() - dy
		x = max(0, min(frame_right + HELP_GAP, root.winfo_screenwidth() - (win.winfo_reqwidth() + 2 * dx)))
		win.geometry(f"+{x}+{max(0, frame_top)}")
		win.deiconify()


def main() -> None:
	App().run()


if __name__ == "__main__":
	main()
