import tkinter as tk
from src.gui import CompoundCalculatorApp

def main():
    root = tk.Tk()
    # Set icon if available, etc.
    app = CompoundCalculatorApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()

