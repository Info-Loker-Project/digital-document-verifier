"""Main application window setup."""
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from .theme import TACTICAL_COLORS, resolve_background_path


class DigitalVerifierApp(ctk.CTk):
    """Root application class."""
    
    def __init__(self):
        """Initialize main application window."""
        super().__init__()
        
        # Configure appearance
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("dark-blue")
        
        # Window setup
        self.title("MILITARY - DIGITAL DOCUMENT VERIFIER")
        self.geometry("1180x780")
        self.minsize(1024, 700)
        self.configure(fg_color=TACTICAL_COLORS["bg_root"])

        self._background_source = None
        self._background_label = None
        self._background_image = None
        self._background_refresh_job = None
        self._last_background_size = (0, 0)

        self._init_background_layer()
        self.bind("<Configure>", self._on_window_resize)
        
        # Will be populated by MainWindow
        self.main_window = None

    @staticmethod
    def _hex_to_rgb(hex_color):
        """Convert hex color (e.g. #112233) into RGB tuple."""
        value = hex_color.lstrip("#")
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))

    def _init_background_layer(self):
        """Initialize tactical background layer from local assets."""
        background_path = resolve_background_path()
        if not background_path:
            return

        try:
            self._background_source = Image.open(background_path).convert("RGB")
        except Exception:
            self._background_source = None
            return

        self._background_label = ctk.CTkLabel(self, text="")
        self._background_label.place(relx=0, rely=0, relwidth=1, relheight=1)
        self._background_label.lower()
        self.after(10, lambda: self._refresh_background(force=True))

    def _on_window_resize(self, event):
        """Throttle background redraw to keep resize smooth."""
        if event.widget is not self or self._background_source is None:
            return

        if self._background_refresh_job is not None:
            self.after_cancel(self._background_refresh_job)
        self._background_refresh_job = self.after(120, self._refresh_background)

    def _build_tactical_background(self, size):
        """Build resized background image with tactical tint and vignette."""
        if self._background_source is None:
            return None

        width, height = size
        if width < 2 or height < 2:
            return None

        try:
            resample = Image.Resampling.LANCZOS
        except AttributeError:
            resample = Image.LANCZOS

        base = ImageOps.fit(self._background_source, (width, height), method=resample)
        base = base.filter(ImageFilter.GaussianBlur(radius=1.3))

        tint_layer = Image.new("RGB", (width, height), self._hex_to_rgb(TACTICAL_COLORS["bg_surface"]))
        base = Image.blend(base, tint_layer, 0.62)

        # Keep center readable while edges stay darker.
        center_mask = Image.new("L", (width, height), 0)
        draw = ImageDraw.Draw(center_mask)
        draw.ellipse(
            (
                int(width * 0.06),
                int(height * 0.03),
                int(width * 0.94),
                int(height * 0.97),
            ),
            fill=200,
        )
        center_mask = center_mask.filter(
            ImageFilter.GaussianBlur(radius=max(40, int(min(width, height) * 0.08)))
        )
        edge_mask = ImageOps.invert(center_mask).point(lambda p: min(255, int(p * 0.90)))
        vignette = Image.new("RGB", (width, height), (6, 9, 6))
        base = Image.composite(vignette, base, edge_mask)

        base = ImageEnhance.Contrast(base).enhance(1.08)
        base = ImageEnhance.Color(base).enhance(0.72)
        base = ImageEnhance.Brightness(base).enhance(0.90)
        return base

    def _refresh_background(self, force=False):
        """Render and apply background image to current window size."""
        self._background_refresh_job = None
        if self._background_source is None or self._background_label is None:
            return

        current_size = (max(self.winfo_width(), 1), max(self.winfo_height(), 1))
        if not force and current_size == self._last_background_size:
            return

        prepared = self._build_tactical_background(current_size)
        if prepared is None:
            return

        self._background_image = ctk.CTkImage(
            light_image=prepared,
            dark_image=prepared,
            size=current_size,
        )
        self._background_label.configure(image=self._background_image)
        self._background_label.lower()
        self._last_background_size = current_size
    
    def set_main_window(self, main_window):
        """Set the main window component.
        
        Args:
            main_window: MainWindow instance
        """
        self.main_window = main_window
