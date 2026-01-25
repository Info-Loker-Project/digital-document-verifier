"""Main application window setup."""
import customtkinter as ctk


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
        self.geometry("1100x750")
        
        # Will be populated by MainWindow
        self.main_window = None
    
    def set_main_window(self, main_window):
        """Set the main window component.
        
        Args:
            main_window: MainWindow instance
        """
        self.main_window = main_window
