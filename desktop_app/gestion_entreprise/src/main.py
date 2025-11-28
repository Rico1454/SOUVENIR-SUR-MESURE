from .app import App
from .database import initialiser_db

def main():
    """Point d'entrée principal: initialise la DB et lance l'application."""
    initialiser_db()
    app = App()
    app.mainloop()

if __name__ == "__main__":
    main()
