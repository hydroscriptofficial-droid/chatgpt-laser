def main():
    try:
        import tkinter as tk
    except ImportError as exc:
        raise SystemExit(
            "Tkinter is unavailable. Install a compatible Tk package "
            "and configure Termux:X11 before launching this UI."
        ) from exc

    root = tk.Tk()
    root.title("DOT AI AGENT v0.0.1")
    root.geometry("720x480")
    label = tk.Label(
        root,
        text="DOT AI AGENT v0.0.1\nX11 presentation layer",
        font=("Sans", 18),
        padx=30,
        pady=30,
    )
    label.pack()
    root.mainloop()

if __name__ == "__main__":
    main()
