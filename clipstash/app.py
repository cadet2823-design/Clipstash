"""ClipStash GUI."""
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from PIL import Image, ImageGrab, ImageTk

from . import __version__, winclip
from .store import Store

POLL_MS = 500
ICONS = {"text": "T", "link": "\U0001F517", "image": "\U0001F5BC"}
FILTERS = [("All", "all"), ("Text", "text"), ("Links", "link"),
           ("Images", "image"), ("Pinned", "pinned")]


def fmt_time(ts):
    import time
    t = time.localtime(ts)
    same_day = time.strftime("%Y%m%d", t) == time.strftime("%Y%m%d")
    return time.strftime("%H:%M" if same_day else "%d %b %H:%M", t)


class App:
    def __init__(self, root):
        self.root = root
        self.store = Store()
        self.last_seq = winclip.sequence_number()
        self.photo = None
        self.filter = tk.StringVar(value="all")
        self.query = tk.StringVar()
        self.on_top = tk.BooleanVar(value=False)
        self._build()
        self.refresh()
        self.capture()  # grab whatever is on the clipboard right now
        self.poll()

    # ---- UI ----------------------------------------------------------
    def _build(self):
        r = self.root
        r.title(f"ClipStash {__version__}")
        r.geometry("820x520")
        r.minsize(620, 380)

        top = ttk.Frame(r, padding=(8, 8, 8, 0))
        top.pack(fill="x")
        search = ttk.Entry(top, textvariable=self.query)
        search.pack(side="left", fill="x", expand=True)
        self.search_entry = search
        self.query.trace_add("write", lambda *_: self.refresh())
        ttk.Checkbutton(top, text="Always on top", variable=self.on_top,
                        command=lambda: r.attributes("-topmost", self.on_top.get())
                        ).pack(side="left", padx=(8, 0))

        tabs = ttk.Frame(r, padding=(8, 6, 8, 0))
        tabs.pack(fill="x")
        for label, value in FILTERS:
            ttk.Radiobutton(tabs, text=label, value=value, variable=self.filter,
                            command=self.refresh).pack(side="left", padx=(0, 10))

        body = ttk.PanedWindow(r, orient="horizontal")
        body.pack(fill="both", expand=True, padx=8, pady=8)

        left = ttk.Frame(body)
        self.tree = ttk.Treeview(left, columns=("k", "preview", "time"),
                                 show="headings", selectmode="browse")
        self.tree.heading("k", text="")
        self.tree.heading("preview", text="Content")
        self.tree.heading("time", text="Copied")
        self.tree.column("k", width=34, stretch=False, anchor="center")
        self.tree.column("preview", width=300)
        self.tree.column("time", width=90, stretch=False)
        sb = ttk.Scrollbar(left, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        body.add(left, weight=3)

        right = ttk.Frame(body, padding=(8, 0, 0, 0))
        self.preview_text = tk.Text(right, wrap="word", state="disabled", height=10)
        self.preview_img = ttk.Label(right, anchor="center")
        self.preview_text.pack(fill="both", expand=True)
        body.add(right, weight=2)

        btns = ttk.Frame(r, padding=(8, 0, 8, 8))
        btns.pack(fill="x")
        ttk.Button(btns, text="Copy (Enter)", command=self.copy_selected).pack(side="left")
        ttk.Button(btns, text="Pin / Unpin", command=self.pin_selected).pack(side="left", padx=6)
        ttk.Button(btns, text="Open link", command=self.open_link).pack(side="left")
        ttk.Button(btns, text="Delete (Del)", command=self.delete_selected).pack(side="left", padx=6)
        ttk.Button(btns, text="Clear unpinned", command=self.clear_all).pack(side="right")
        self.status = ttk.Label(btns, text="")
        self.status.pack(side="right", padx=10)

        self.tree.bind("<<TreeviewSelect>>", lambda e: self.show_preview())
        self.tree.bind("<Double-1>", lambda e: self.copy_selected())
        r.bind("<Return>", lambda e: self.copy_selected()
               if r.focus_get() is not self.search_entry else None)
        r.bind("<Delete>", lambda e: self.delete_selected()
               if r.focus_get() is not self.search_entry else None)
        r.bind("<Control-f>", lambda e: self.search_entry.focus_set())

    def say(self, msg):
        self.status.config(text=msg)
        self.root.after(2500, lambda: self.status.config(text=""))

    # ---- list --------------------------------------------------------
    def selected(self):
        sel = self.tree.selection()
        return self.store.get(sel[0]) if sel else None

    def refresh(self):
        keep = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for item in self.store.search(self.filter.get(), self.query.get()):
            if item["kind"] == "image":
                w, h = item["size"]
                text = f"Image {w}x{h}"
            else:
                text = " ".join(item["content"].split())[:90]
            if item["pinned"]:
                text = "\u2605 " + text
            self.tree.insert("", "end", iid=item["id"],
                             values=(ICONS[item["kind"]], text, fmt_time(item["created"])))
        for iid in keep:
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
        self.show_preview()

    def show_preview(self):
        item = self.selected()
        self.preview_img.pack_forget()
        self.preview_text.pack_forget()
        if item and item["kind"] == "image":
            img = Image.open(self.store.image_path(item))
            img.thumbnail((380, 380))
            self.photo = ImageTk.PhotoImage(img)
            self.preview_img.config(image=self.photo)
            self.preview_img.pack(fill="both", expand=True)
            return
        self.preview_text.pack(fill="both", expand=True)
        self.preview_text.config(state="normal")
        self.preview_text.delete("1.0", "end")
        if item:
            self.preview_text.insert("1.0", item["content"])
        self.preview_text.config(state="disabled")

    # ---- clipboard watching -----------------------------------------
    def poll(self):
        seq = winclip.sequence_number()
        if seq is None or seq != self.last_seq:
            self.last_seq = seq
            self.capture()
        self.root.after(POLL_MS, self.poll)

    def capture(self):
        added = None
        try:
            data = ImageGrab.grabclipboard()
        except Exception:
            data = None
        if isinstance(data, Image.Image):
            added = self.store.add_image(data)
        elif isinstance(data, list) and data:  # files copied in Explorer
            added = self.store.add_text("\n".join(map(str, data)))
        else:
            try:
                added = self.store.add_text(self.root.clipboard_get())
            except tk.TclError:
                pass
        if added:
            self.refresh()

    # ---- actions -----------------------------------------------------
    def copy_selected(self):
        item = self.selected()
        if not item:
            return
        try:
            if item["kind"] == "image":
                winclip.set_image(Image.open(self.store.image_path(item)))
            else:
                self.root.clipboard_clear()
                self.root.clipboard_append(item["content"])
                self.root.update()
        except Exception as exc:
            messagebox.showerror("ClipStash", str(exc))
            return
        self.last_seq = winclip.sequence_number()
        self.say("Copied - paste it anywhere")

    def pin_selected(self):
        item = self.selected()
        if item:
            self.store.toggle_pin(item["id"])
            self.refresh()

    def open_link(self):
        item = self.selected()
        if item and item["kind"] == "link":
            url = item["content"].strip()
            webbrowser.open(url if "://" in url else "https://" + url)

    def delete_selected(self):
        item = self.selected()
        if item:
            nxt = self.tree.next(item["id"]) or self.tree.prev(item["id"])
            self.store.delete(item["id"])
            self.refresh()
            if nxt and self.tree.exists(nxt):
                self.tree.selection_set(nxt)

    def clear_all(self):
        if messagebox.askyesno("ClipStash", "Delete all unpinned items?"):
            self.store.clear_unpinned()
            self.refresh()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()
