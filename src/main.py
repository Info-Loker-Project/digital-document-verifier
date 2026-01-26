from src.gui.app import DigitalVerifierApp
from src.gui.main_window import MainWindow


def main():
    """Initialize and run the application."""
    app = DigitalVerifierApp()
    main_window = MainWindow(app)
    app.set_main_window(main_window)
    app.mainloop()


if __name__ == "__main__":
    main()
