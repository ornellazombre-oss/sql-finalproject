"""
OrCineLog — Movie/TV Watchlist App
GUI: Tkinter  |  Database: SQLite (watchlist.db)

Tables:
  genres        (id, name)
  titles        (id, title, type, year, rating, status, genre_id, notes, date_added)

SQL commands used:
  CREATE TABLE, INSERT, SELECT (single table + JOIN across 2 tables), UPDATE, DELETE
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
import os
from datetime import date

DB_PATH = "watchlist.db"

# Colour palette (Modern Light) 
BG        = "#f8fafc"
SURFACE   = "#ffffff"
SURFACE2  = "#eef2f7"

ACCENT    = "#4f46e5"   
ACCENT2   = "#06b6d4"  

TEXT      = "#0f172a"
TEXT_DIM  = "#475569"

GREEN     = "#16a34a"
RED       = "#dc2626"
FONT_H1   = ("Georgia", 20, "bold")
FONT_H2   = ("Georgia", 13, "bold")
FONT_BODY = ("Courier New", 11)
FONT_SM   = ("Courier New", 9)

STATUS_OPTIONS = ["Want to Watch", "Watching", "Completed", "Dropped"]
TYPE_OPTIONS   = ["Movie", "TV Show", "Mini-series", "Documentary", "Anime"]
RATING_OPTIONS = ["—", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"]

#  Database helpers 

def get_connection():
    return sqlite3.connect(DB_PATH)


def init_db():
    with get_connection() as con:
        cur = con.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS genres (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS titles (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                title      TEXT NOT NULL,
                type       TEXT NOT NULL DEFAULT 'Movie',
                year       INTEGER,
                rating     INTEGER,
                status     TEXT NOT NULL DEFAULT 'Want to Watch',
                genre_id   INTEGER REFERENCES genres(id),
                notes      TEXT,
                date_added TEXT NOT NULL
            )
        """)
        # Seed genres if empty
        cur.execute("SELECT COUNT(*) FROM genres")
        if cur.fetchone()[0] == 0:
            for g in ["Action", "Comedy", "Drama", "Horror", "Sci-Fi",
                      "Thriller", "Romance", "Animation", "Documentary", "Fantasy"]:
                cur.execute("INSERT INTO genres (name) VALUES (?)", (g,))
        con.commit()


def fetch_genres():
    with get_connection() as con:
        return con.execute("SELECT id, name FROM genres ORDER BY name").fetchall()


def insert_title(title, typ, year, rating, status, genre_id, notes):
    with get_connection() as con:
        con.execute(
            "INSERT INTO titles (title, type, year, rating, status, genre_id, notes, date_added) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (title, typ, year, rating, status, genre_id, notes, str(date.today()))
        )
        con.commit()


def update_title(tid, title, typ, year, rating, status, genre_id, notes):
    with get_connection() as con:
        con.execute(
            "UPDATE titles SET title=?, type=?, year=?, rating=?, status=?, "
            "genre_id=?, notes=? WHERE id=?",
            (title, typ, year, rating, status, genre_id, notes, tid)
        )
        con.commit()


def delete_title(tid):
    with get_connection() as con:
        con.execute("DELETE FROM titles WHERE id=?", (tid,))
        con.commit()


def fetch_titles(search="", status_filter="All", type_filter="All"):
    
    query = """
        SELECT t.id, t.title, t.type, t.year, t.rating,
               t.status, COALESCE(g.name,'—') AS genre, t.notes, t.date_added
        FROM   titles t
        LEFT JOIN genres g ON t.genre_id = g.id
        WHERE  1=1
    """
    params = []
    if search:
        query += " AND t.title LIKE ?"
        params.append(f"%{search}%")
    if status_filter != "All":
        query += " AND t.status = ?"
        params.append(status_filter)
    if type_filter != "All":
        query += " AND t.type = ?"
        params.append(type_filter)
    query += " ORDER BY t.date_added DESC"
    with get_connection() as con:
        return con.execute(query, params).fetchall()


def fetch_stats():
   
    with get_connection() as con:
        total      = con.execute("SELECT COUNT(*) FROM titles").fetchone()[0]
        completed  = con.execute("SELECT COUNT(*) FROM titles WHERE status='Completed'").fetchone()[0]
        avg_rating = con.execute("SELECT ROUND(AVG(rating),1) FROM titles WHERE rating IS NOT NULL").fetchone()[0]
        top_genre  = con.execute("""
            SELECT g.name, COUNT(*) as cnt
            FROM titles t JOIN genres g ON t.genre_id = g.id
            GROUP BY g.name ORDER BY cnt DESC LIMIT 1
        """).fetchone()
    return total, completed, avg_rating or "—", top_genre[0] if top_genre else "—"


#  Entry / Edit Dialog 

class TitleDialog(tk.Toplevel):
    def __init__(self, parent, genres, existing=None):
        super().__init__(parent)
        self.result = None
        self.genres = genres         
        self.existing = existing      

        self.title("Edit Entry" if existing else "Add New Title")
        self.configure(bg=SURFACE)
        self.resizable(False, False)
        self.grab_set()

        pad = {"padx": 14, "pady": 6}

        def lbl(text):
            return tk.Label(self, text=text, bg=SURFACE, fg=TEXT_DIM, font=FONT_SM, anchor="w")

        # Title
        lbl("TITLE *").grid(row=0, column=0, sticky="w", **pad)
        self.e_title = tk.Entry(self, bg=SURFACE2, fg=TEXT, insertbackground=ACCENT,
                                font=FONT_BODY, relief="flat", width=36)
        self.e_title.grid(row=0, column=1, **pad)

        # Type
        lbl("TYPE").grid(row=1, column=0, sticky="w", **pad)
        self.v_type = tk.StringVar(value="Movie")
        cb_type = ttk.Combobox(self, textvariable=self.v_type, values=TYPE_OPTIONS,
                               state="readonly", width=33, font=FONT_BODY)
        cb_type.grid(row=1, column=1, **pad)

        # Year
        lbl("YEAR").grid(row=2, column=0, sticky="w", **pad)
        self.e_year = tk.Entry(self, bg=SURFACE2, fg=TEXT, insertbackground=ACCENT,
                               font=FONT_BODY, relief="flat", width=36)
        self.e_year.grid(row=2, column=1, **pad)

        # Rating
        lbl("RATING  /10").grid(row=3, column=0, sticky="w", **pad)
        self.v_rating = tk.StringVar(value="—")
        cb_rating = ttk.Combobox(self, textvariable=self.v_rating, values=RATING_OPTIONS,
                                 state="readonly", width=33, font=FONT_BODY)
        cb_rating.grid(row=3, column=1, **pad)

        # Status
        lbl("STATUS").grid(row=4, column=0, sticky="w", **pad)
        self.v_status = tk.StringVar(value="Want to Watch")
        cb_status = ttk.Combobox(self, textvariable=self.v_status, values=STATUS_OPTIONS,
                                 state="readonly", width=33, font=FONT_BODY)
        cb_status.grid(row=4, column=1, **pad)

        # Genre
        lbl("GENRE").grid(row=5, column=0, sticky="w", **pad)
        self.v_genre = tk.StringVar(value="—")
        genre_names = ["—"] + [g[1] for g in genres]
        cb_genre = ttk.Combobox(self, textvariable=self.v_genre, values=genre_names,
                                state="readonly", width=33, font=FONT_BODY)
        cb_genre.grid(row=5, column=1, **pad)

        # Notes
        lbl("NOTES").grid(row=6, column=0, sticky="nw", **pad)
        self.t_notes = tk.Text(self, bg=SURFACE2, fg=TEXT, insertbackground=ACCENT,
                               font=FONT_BODY, relief="flat", width=36, height=4)
        self.t_notes.grid(row=6, column=1, **pad)

        # Buttons
        btn_frame = tk.Frame(self, bg=SURFACE)
        btn_frame.grid(row=7, column=0, columnspan=2, pady=12)
        tk.Button(btn_frame, text="  SAVE  ", bg=ACCENT, fg=BG, font=FONT_H2,
                  relief="flat", cursor="hand2", command=self._save).pack(side="left", padx=8)
        tk.Button(btn_frame, text="CANCEL", bg=SURFACE2, fg=TEXT_DIM, font=FONT_BODY,
                  relief="flat", cursor="hand2", command=self.destroy).pack(side="left", padx=8)

        # Pre-fill if editing
        if existing:
           
            self.e_title.insert(0, existing[1])
            self.v_type.set(existing[2])
            if existing[3]: self.e_year.insert(0, str(existing[3]))
            self.v_rating.set(str(existing[4]) if existing[4] else "—")
            self.v_status.set(existing[5])
            self.v_genre.set(existing[6] if existing[6] else "—")
            if existing[7]: self.t_notes.insert("1.0", existing[7])

    def _save(self):
        title = self.e_title.get().strip()
        if not title:
            messagebox.showwarning("Missing", "Title is required.", parent=self)
            return
        year_raw = self.e_year.get().strip()
        year = int(year_raw) if year_raw.isdigit() else None
        rating_raw = self.v_rating.get()
        rating = int(rating_raw) if rating_raw != "—" else None
        genre_name = self.v_genre.get()
        genre_id = next((g[0] for g in self.genres if g[1] == genre_name), None)
        notes = self.t_notes.get("1.0", "end").strip()
        self.result = (title, self.v_type.get(), year, rating,
                       self.v_status.get(), genre_id, notes)
        self.destroy()


#  Main Application

class CineLogApp(tk.Tk):
    def __init__(self):
        super().__init__()
        init_db()
        self.genres = fetch_genres()

        self.title("OrCineLog — My Watchlist")
        self.configure(bg=BG)
        self.geometry("1080x680")
        self.minsize(860, 560)

        self._apply_styles()
        self._build_ui()
        self._refresh_list()
        self._refresh_stats()

    # ttk style 

    def _apply_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("Treeview",
                         background=SURFACE, fieldbackground=SURFACE,
                         foreground=TEXT, rowheight=30, font=FONT_BODY,
                         borderwidth=0, relief="flat")
        style.configure("Treeview.Heading",
                         background=SURFACE2, foreground=ACCENT,
                         font=("Courier New", 10, "bold"), relief="flat")
        style.map("Treeview",
                  background=[("selected", ACCENT2)],
                  foreground=[("selected", TEXT)])
        style.configure("TCombobox",
                         fieldbackground=SURFACE2, background=SURFACE2,
                         foreground=TEXT, selectbackground=ACCENT2,
                         arrowcolor=ACCENT, borderwidth=0)
        style.configure("Vertical.TScrollbar",
                         background=SURFACE2, troughcolor=BG,
                         arrowcolor=ACCENT, borderwidth=0)

    # UI construction 

    def _build_ui(self):
        # Header
        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", padx=24, pady=(18, 4))
        tk.Label(header, text="● OrCINELOG", font=FONT_H1, bg=BG,
                 fg=ACCENT).pack(side="left")
        tk.Label(header, text="  your personal watchlist", font=FONT_SM,
                 bg=BG, fg=TEXT_DIM).pack(side="left", padx=8, pady=4)

        # Toolbar
        toolbar = tk.Frame(self, bg=BG)
        toolbar.pack(fill="x", padx=24, pady=6)

        # Search
        tk.Label(toolbar, text="SEARCH", bg=BG, fg=TEXT_DIM, font=FONT_SM).pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh_list())
        search_entry = tk.Entry(toolbar, textvariable=self.search_var,
                                bg=SURFACE2, fg=TEXT, insertbackground=ACCENT,
                                font=FONT_BODY, relief="flat", width=22)
        search_entry.pack(side="left", padx=(6, 16), ipady=4)

        # Status filter
        tk.Label(toolbar, text="STATUS", bg=BG, fg=TEXT_DIM, font=FONT_SM).pack(side="left")
        self.status_var = tk.StringVar(value="All")
        status_cb = ttk.Combobox(toolbar, textvariable=self.status_var,
                                 values=["All"] + STATUS_OPTIONS,
                                 state="readonly", width=16, font=FONT_BODY)
        status_cb.pack(side="left", padx=(6, 16))
        self.status_var.trace_add("write", lambda *_: self._refresh_list())

        # Type filter
        tk.Label(toolbar, text="TYPE", bg=BG, fg=TEXT_DIM, font=FONT_SM).pack(side="left")
        self.type_var = tk.StringVar(value="All")
        type_cb = ttk.Combobox(toolbar, textvariable=self.type_var,
                                values=["All"] + TYPE_OPTIONS,
                                state="readonly", width=14, font=FONT_BODY)
        type_cb.pack(side="left", padx=(6, 24))
        self.type_var.trace_add("write", lambda *_: self._refresh_list())

        # Action buttons
        for text, color, cmd in [
            ("+ ADD", ACCENT, self._on_add),
            ("✎ EDIT", ACCENT2, self._on_edit),
            ("✕ DELETE", RED, self._on_delete),
        ]:
            tk.Button(toolbar, text=text, bg=color, fg=BG, font=("Courier New", 10, "bold"),
                      relief="flat", padx=12, pady=4, cursor="hand2",
                      command=cmd).pack(side="left", padx=4)

        # Main area: treeview + stats sidebar
        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True, padx=24, pady=8)

        # Treeview frame
        tree_frame = tk.Frame(main, bg=SURFACE, bd=0)
        tree_frame.pack(side="left", fill="both", expand=True)

        cols = ("title", "type", "year", "rating", "status", "genre", "added")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="browse")

        headings = {
            "title":  ("Title", 260),
            "type":   ("Type", 100),
            "year":   ("Year", 60),
            "rating": ("⭐ /10", 65),
            "status": ("Status", 130),
            "genre":  ("Genre", 110),
            "added":  ("Added", 100),
        }
        for col, (label, width) in headings.items():
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, minwidth=40, anchor="center" if col != "title" else "w")

        scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _: self._on_edit())

        # Status colour tags
        self.tree.tag_configure("Completed",      foreground=GREEN)
        self.tree.tag_configure("Watching",       foreground=ACCENT)
        self.tree.tag_configure("Dropped",        foreground=RED)
        self.tree.tag_configure("Want to Watch",  foreground=TEXT_DIM)

        # Stats sidebar
        self.sidebar = tk.Frame(main, bg=SURFACE, width=180)
        self.sidebar.pack(side="right", fill="y", padx=(12, 0))
        self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar, text="MY STATS", bg=SURFACE, fg=ACCENT,
                 font=FONT_H2).pack(pady=(18, 10))

        self.stat_labels = {}
        for key, label in [("total", "Total titles"), ("completed", "Completed"),
                            ("avg", "Avg rating"), ("genre", "Top genre")]:
            frm = tk.Frame(self.sidebar, bg=SURFACE2, pady=10)
            frm.pack(fill="x", padx=12, pady=5)
            tk.Label(frm, text=label.upper(), bg=SURFACE2, fg=TEXT_DIM,
                     font=FONT_SM).pack()
            v = tk.Label(frm, text="—", bg=SURFACE2, fg=TEXT, font=FONT_H2)
            v.pack()
            self.stat_labels[key] = v

        # Notes preview at bottom of sidebar
        tk.Label(self.sidebar, text="NOTES", bg=SURFACE, fg=ACCENT,
                 font=FONT_SM).pack(pady=(18, 4))
        self.notes_box = tk.Text(self.sidebar, bg=SURFACE2, fg=TEXT_DIM,
                                 font=FONT_SM, relief="flat", wrap="word",
                                 width=22, height=7, state="disabled")
        self.notes_box.pack(padx=12, fill="x")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        # Status bar
        self.statusbar = tk.Label(self, text="", bg=SURFACE2, fg=TEXT_DIM,
                                  font=FONT_SM, anchor="w")
        self.statusbar.pack(fill="x", side="bottom")

    # Data actions 

    def _refresh_list(self):
        self._data = fetch_titles(
            search=self.search_var.get(),
            status_filter=self.status_var.get(),
            type_filter=self.type_var.get()
        )
        self.tree.delete(*self.tree.get_children())
        for row in self._data:
            # row: id, title, type, year, rating, status, genre, notes, date_added
            rating_str = f"{row[4]}/10" if row[4] else "—"
            self.tree.insert("", "end", iid=str(row[0]),
                             values=(row[1], row[2], row[3] or "—",
                                     rating_str, row[5], row[6], row[8]),
                             tags=(row[5],))
        self.statusbar.config(text=f"  {len(self._data)} title(s) shown")

    def _refresh_stats(self):
        total, completed, avg, genre = fetch_stats()
        self.stat_labels["total"].config(text=str(total))
        self.stat_labels["completed"].config(text=str(completed))
        self.stat_labels["avg"].config(text=str(avg))
        self.stat_labels["genre"].config(text=str(genre))

    def _selected_id(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def _on_select(self, _):
        tid = self._selected_id()
        if tid is None:
            return
        row = next((r for r in self._data if r[0] == tid), None)
        notes = (row[7] or "No notes.") if row else ""
        self.notes_box.config(state="normal")
        self.notes_box.delete("1.0", "end")
        self.notes_box.insert("1.0", notes)
        self.notes_box.config(state="disabled")

    def _on_add(self):
        dlg = TitleDialog(self, self.genres)
        self.wait_window(dlg)
        if dlg.result:
            insert_title(*dlg.result)
            self._refresh_list()
            self._refresh_stats()

    def _on_edit(self):
        tid = self._selected_id()
        if tid is None:
            messagebox.showinfo("Select", "Please select a title to edit.")
            return
        row = next((r for r in self._data if r[0] == tid), None)
        dlg = TitleDialog(self, self.genres, existing=row)
        self.wait_window(dlg)
        if dlg.result:
            update_title(tid, *dlg.result)
            self._refresh_list()
            self._refresh_stats()

    def _on_delete(self):
        tid = self._selected_id()
        if tid is None:
            messagebox.showinfo("Select", "Please select a title to delete.")
            return
        row = next((r for r in self._data if r[0] == tid), None)
        if messagebox.askyesno("Delete", f'Remove "{row[1]}" from your list?'):
            delete_title(tid)
            self._refresh_list()
            self._refresh_stats()


#  Entry point

if __name__ == "__main__":
    app = CineLogApp()
    app.mainloop()
