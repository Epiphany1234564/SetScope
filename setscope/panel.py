"""Windows editor review panel. Engine calls live behind the Actions interface."""
import _tkinter
import tkinter as tk
from tkinter import ttk

from . import __version__
from .ui_model import KINDS, NAMES, PAGE_SIZE, SHORT_RULES, STATUS, display_name, evidence, has_asset, kind, matching

BG = "#171b21"
SURFACE = "#222830"
ROW = "#262d36"
EDGE = "#35404a"
INK = "#edf3f6"
MUTED = "#a5b4c3"
MINT = "#65e0c3"
ORANGE = "#ffbc74"
SELECTED = "#17524c"


class Panel:
    def __init__(self, actions, zh, on_close):
        self.actions = actions
        self.zh = zh
        self.report = self.page = self.number = None
        self.group = "findings"
        self.category = "all"
        self.offset = 0
        self.busy = self.closed = False
        root = self.root = tk.Tk(className="SetScope")
        root.withdraw()
        root.protocol("WM_DELETE_WINDOW", on_close)
        root.title("SetScope   /   UE5")
        root.configure(bg=BG)
        self.scale = min(1.45, max(1.0, root.winfo_fpixels("1i") / 96),
                         root.winfo_screenwidth() / 1100, root.winfo_screenheight() / 810)
        root.minsize(self.px(940), self.px(614))
        w = min(self.px(1140), root.winfo_screenwidth() - 32)
        h = min(self.px(740), root.winfo_screenheight() - 85)
        root.geometry(f"{w}x{h}+{max(0,(root.winfo_screenwidth()-w)//2)}+{max(0,(root.winfo_screenheight()-h)//2)}")
        self.query = tk.StringVar(root)
        self.query.trace_add("write", lambda *_: self.refresh())
        self.status = tk.StringVar(root)
        self.draw()
        root.update_idletasks()

    def px(self, n):
        return round(n * self.scale)

    def font(self, size=13, bold=False):
        return ("Microsoft YaHei UI" if self.zh else "Segoe UI", -self.px(size), "bold" if bold else "normal")

    def t(self, en, cn):
        return cn if self.zh else en

    def label(self, parent, text="", color=INK, size=13, bold=False, **kw):
        return tk.Label(parent, text=text, fg=color, bg=parent["bg"], font=self.font(size, bold),
                        anchor="w", justify="left", bd=0, **kw)

    def button(self, parent, text, command, primary=False):
        return tk.Button(parent, text=text, command=command, font=self.font(13, True),
                         bg=MINT if primary else EDGE, fg=BG if primary else INK,
                         activebackground="#92f0d8" if primary else SELECTED,
                         activeforeground=BG if primary else INK, cursor="hand2",
                         disabledforeground="#83909a", relief="flat", bd=0,
                         padx=self.px(12), pady=self.px(7), highlightthickness=0)

    def draw(self):
        for child in self.root.winfo_children():
            child.destroy()
        t = self.t
        bar = tk.Frame(self.root, bg=BG, padx=18, pady=14)
        bar.pack(fill="x")
        logo = tk.Canvas(bar, width=32, height=32, bg=BG, highlightthickness=0)
        logo.pack(side="left", padx=(0, 8))
        for pos, color in [(12, "#22685e"), (6, "#39a68e"), (0, MINT)]:
            logo.create_polygon(1, 9+pos, 16, 1+pos, 31, 9+pos, 16, 17+pos, fill=color)
        self.label(bar, "SetScope", INK, 21, True).pack(side="left")
        self.label(bar, "v" + __version__, MUTED, 12).pack(side="left", padx=10)
        self.locale = self.button(bar, t("中文", "English"), self.toggle_language)
        self.locale.pack(side="right")
        self.folder = self.button(bar, t("Files", "报告目录"), lambda: self.open_report(True))
        self.folder.pack(side="right", padx=7)
        self.html = self.button(bar, t("Open HTML", "完整报告"), self.open_report)
        self.html.pack(side="right")
        self.scan_selection = self.button(bar, t("Scan selection", "扫描选中"), lambda: self.scan(True))
        self.scan_selection.pack(side="right", padx=(7, 18))
        self.scan_level = self.button(bar, t("Scan level", "扫描关卡"), self.scan, True)
        self.scan_level.pack(side="right")

        self.scene = self.label(self.root, color=MUTED, size=13)
        self.scene.pack(fill="x", padx=19, pady=(0, 11))
        strip = tk.Frame(self.root, bg=BG)
        strip.pack(fill="x", padx=15)
        self.metrics = []
        for i, heading in enumerate((t("Findings", "待检查"), t("Actors", "相关 Actor"),
                                     t("LOD0 × placements", "加权 LOD0 三角形"), t("Textures", "候选纹理"),
                                     t("Shadow lights¹", "可移动投影灯"))):
            strip.columnconfigure(i, weight=1, uniform="metric")
            card = tk.Frame(strip, bg=SURFACE, padx=12, pady=8)
            card.grid(row=0, column=i, sticky="nsew", padx=3)
            self.label(card, heading, MUTED, 12).pack(anchor="w")
            value = self.label(card, "—", MINT if i == 0 else INK, 22, True)
            value.pack(anchor="w")
            self.metrics.append(value)

        controls = tk.Frame(self.root, bg=BG)
        controls.pack(fill="x", padx=18, pady=12)
        self.tabs = {}
        for key, text in [("findings", t("Findings", "问题清单")), ("inventory", t("Inventory", "资源清单"))]:
            b = self.button(controls, text, lambda k=key: self.tab(k))
            b.pack(side="left", padx=(0, 4))
            self.tabs[key] = b
        self.label(controls, t("Search", "搜索"), MUTED).pack(side="left", padx=(14, 7))
        self.search = tk.Entry(controls, textvariable=self.query, fg=INK, bg=SURFACE, bd=0,
                               insertbackground=MINT, font=self.font(14), relief="flat", width=18)
        self.search.pack(side="left", fill="x", expand=True, ipady=self.px(7))
        self.button(controls, "×", lambda: self.query.set("")).pack(side="left", padx=(0, 9))
        self.filters = {}
        for key in KINDS:
            b = self.button(controls, t(*NAMES[key]), lambda k=key: self.filter_by(k))
            b.configure(padx=self.px(8))
            b.pack(side="left", padx=(2, 0))
            self.filters[key] = b

        footer = tk.Frame(self.root, bg=BG, padx=18, pady=10)
        footer.pack(side="bottom", fill="x")
        self.status_label = self.label(footer, textvariable=self.status, size=12, color=MUTED)
        self.status_label.pack(side="left", fill="x", expand=True)
        self.label(footer, t("Static estimate  ·  ¹ Movable only", "静态估算  ·  请在目标设备复测"),
                   MUTED, 12).pack(side="right")
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=18)
        side = tk.Frame(body, bg=SURFACE, width=self.px(330), padx=15, pady=12)
        side.pack(side="right", fill="y", padx=(12, 0))
        side.pack_propagate(False)
        main = tk.Frame(body, bg=SURFACE)
        main.pack(fill="both", expand=True)
        nav = tk.Frame(main, bg=SURFACE, padx=10, pady=6)
        nav.pack(side="bottom", fill="x")
        self.count = self.label(nav, color=MUTED, size=12)
        self.count.pack(side="left")
        self.next = self.button(nav, "›", lambda: self.turn(1))
        self.prev = self.button(nav, "‹", lambda: self.turn(-1))
        for b in (self.next, self.prev):
            b.configure(pady=1)
            b.pack(side="right", padx=2)

        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Treeview", background=SURFACE, foreground=INK, fieldbackground=SURFACE,
                        rowheight=self.px(36), font=self.font(13), borderwidth=0, relief="flat")
        style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        style.configure("Treeview.Heading", background=EDGE, foreground=INK, borderwidth=0,
                        font=self.font(12, True), padding=(6, self.px(7)), relief="flat")
        style.map("Treeview", background=[("selected", SELECTED)], foreground=[("selected", "white")])
        style.map("Treeview.Heading", background=[("active", EDGE)])
        style.configure("Vertical.TScrollbar", troughcolor=BG, background=EDGE, darkcolor=EDGE, lightcolor=EDGE, bordercolor=BG,
                        arrowcolor=INK, borderwidth=0, width=self.px(12))
        scroll = ttk.Scrollbar(main, orient='vertical', style='Vertical.TScrollbar')
        scroll.pack(side="right", fill="y")
        self.tree = ttk.Treeview(main, columns=("rule", "name", "metric", "refs"), show="headings",
                                 selectmode="browse", yscrollcommand=scroll.set)
        scroll.configure(command=self.tree.yview)
        for col, title, width in [("rule", t("Rule", "规则"), 184), ("name", t("Asset / actor", "资源或对象"), 200),
                                  ("metric", t("Value / limit", "当前 / 预算"), 142), ("refs", "Actors", 66)]:
            self.tree.column(col, anchor="w", width=self.px(width), minwidth=self.px(55), stretch=col == "name")
            self.tree.heading(col, anchor="w", text=title)
        self.tree.tag_configure("hot", foreground=ORANGE)
        self.tree.tag_configure("stripe", background=ROW)
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.read_selection)
        self.tree.bind("<Double-1>", lambda e: self.select())
        self.tree.bind("<Return>", lambda e: self.select())
        self.root.bind("<Control-f>", lambda e: self.search.focus_set())

        self.pick_all = self.button(side, t("Select actors", "在关卡选中"), self.select, True)
        self.pick_all.pack(side="bottom", fill="x", pady=(7, 0))
        self.browse_button = self.button(side, t("Find in Content Browser", "在内容浏览器定位"), self.browse)
        self.browse_button.pack(side="bottom", fill="x", pady=(7, 0))
        self.badge = self.label(side, color=MINT, size=12, bold=True)
        self.badge.pack(fill="x")
        self.title = self.label(side, size=17, bold=True, wraplength=self.px(286))
        self.title.pack(fill="x", pady=(4, 5))
        self.path = tk.Text(side, font=self.font(12), relief="flat", bd=0, bg=BG, fg=MUTED,
                            selectbackground=SELECTED, width=15, height=2, wrap="char", padx=5, pady=4)
        self.path.pack(fill="x")
        self.tip = self.label(side, size=13, wraplength=self.px(288))
        self.tip.pack(fill="x", pady=9)
        self.owners_title = self.label(side, t("Double-click one actor to select", "双击列表中的单个 Actor 可单独选中"),
                                       MUTED, 12)
        self.owners_title.pack(fill="x", pady=(2, 4))
        actors = tk.Frame(side, bg=BG)
        actors.pack(fill="both", expand=True)
        slider = ttk.Scrollbar(actors, orient="vertical", style="Vertical.TScrollbar")
        slider.pack(side="right", fill="y")
        self.owners = tk.Listbox(actors, font=self.font(13), bg=BG, fg=INK, relief="flat",
                                 selectbackground=SELECTED, bd=0, highlightthickness=0, height=3,
                                 yscrollcommand=slider.set, exportselection=False, activestyle="none")
        slider.configure(command=self.owners.yview)
        self.owners.pack(fill="both", expand=True)
        self.owners.bind("<Double-1>", self.select_one)
        self.owners.bind("<Return>", self.select_one)
        self.refresh()

    def present(self):
        self.root.deiconify()
        self.root.lift()

    def pump(self):
        # Never run a second mainloop or drain an unbounded queue inside a Slate tick.
        for _ in range(40):
            if self.closed or not self.root.tk.dooneevent(_tkinter.DONT_WAIT):
                break

    def destroy(self):
        self.closed = True
        self.root.destroy()

    def notice(self, text, error=False):
        self.status_label.configure(fg=ORANGE if error else MUTED)
        self.status.set(str(text).splitlines()[0][:145] if text else "")

    def toggle_language(self):
        self.zh = not self.zh
        self.status.set(self.t("Select a row to inspect references.", "单击条目查看引用与建议。"))
        self.draw()

    def scan(self, selected=False):
        if self.busy:
            return
        self.busy = True
        self.notice(self.t("Reading loaded components…", "正在读取已加载的组件…"))
        self.root.configure(cursor="watch")
        self.root.update_idletasks()
        try:
            report, page = self.actions.scan(selected)
            self.report, self.page = report, page
            self.group, self.category = "findings", "all"
            self.query.set("")
            self.refresh()
            missing = len(report["warnings"]) + len(report["comparison_warnings"])
            if missing:
                self.notice(self.t(f"Partial data · {missing} warnings. Open HTML for details.",
                                   f"数据不完整，有 {missing} 条警告，请查看完整报告。"), True)
            elif report["previous"] is not None:
                raised = sum(f["status"] in ("new", "worse") for f in report["findings"])
                gone = len(report["gone"])
                self.notice(self.t(f"Since last scan   ·   {raised} new or higher   /   {gone} no longer flagged",
                                   f"与上次扫描相比   ·   {raised} 项新增或升高   /   {gone} 项不再触发"))
            else:
                self.notice(self.t("Scan complete. Select a row to inspect references.", "扫描完成，单击条目查看引用与建议。"))
        except Exception as exc:
            if str(exc) == "Select actors first":
                exc = self.t("Select at least one actor first.", "请先在关卡中选中至少一个 Actor。")
            self.notice(self.t("Scan failed. ", "未完成扫描。") + str(exc) +
                        (self.t(" Previous scan retained.", " 已保留上次结果。") if self.report else ""), True)
        finally:
            self.root.configure(cursor="")
            self.busy = False

    def tab(self, group):
        self.group = group
        self.refresh()

    def filter_by(self, category):
        self.category = category
        self.refresh()

    def turn(self, direction):
        self.offset += direction * PAGE_SIZE
        self.refresh(reset=False)

    def refresh(self, reset=True):
        if reset:
            self.offset = 0
        for buttons, active in ((self.tabs, self.group), (self.filters, self.category)):
            for key, b in buttons.items():
                b.configure(bg=SELECTED if key == active else EDGE, fg=MINT if key == active else INK)
        r, t = self.report, self.t
        self.tree.delete(*self.tree.get_children())
        self.tree.column("rule", width=self.px(184 if self.group == "findings" else 104))
        for b in (self.html, self.folder):
            b.configure(state="normal" if self.page else "disabled")
        self.tree.heading("rule", text=t("Rule", "规则") if self.group == "findings" else t("Type", "类型"))
        self.tree.heading("metric", text=t("Value / limit", "当前 / 预算") if self.group == "findings" else t("Uses", "摆放数"))
        numbers = []
        if r:
            totals = r["totals"]
            scope = t("Selection", "选中范围") if r["scope"] == "selected" else t("Loaded level", "已加载关卡")
            self.scene.configure(text=f"{scope}    /    {r['scene']}    ·    UE {r['engine']}")
            for label, value in zip(self.metrics, [len(r["findings"]), totals["actors"], totals["placed_triangles"],
                                                   totals["textures"], totals["movable_shadows"]]):
                label.configure(text=f"{value:,}")
            numbers = list(matching(r, self.group, self.category, self.query.get()))
        shown = numbers[self.offset:self.offset + PAGE_SIZE]
        for i, number in enumerate(shown):
            row = r[self.group][number - 1]
            hot = row.get("priority") == "review"
            tags = (["stripe"] if i % 2 else []) + (["hot"] if hot else [])
            value = evidence(row, self.zh) if "rule" in row else f"{row['count']:,}"
            code = row["rule"] + "    " + t(*SHORT_RULES[row["rule"]]) if "rule" in row else t(*NAMES[kind(row)])
            self.tree.insert("", "end", iid=str(number), tags=tags,
                             values=(code, display_name(row, r), value, len(row["actors"])))
        self.prev.configure(state="normal" if self.offset else "disabled")
        self.next.configure(state="normal" if len(numbers) > self.offset + PAGE_SIZE else "disabled")
        self.count.configure(text=(f"{self.offset+1} – {self.offset+len(shown)}   /   {len(numbers)}"
                                   if shown else t("No matching entries", "没有匹配项")))
        if shown:
            self.tree.selection_set(str(shown[0]))
            self.tree.focus(str(shown[0]))
            self.tree.yview_moveto(0)
        self.read_selection()

    def read_selection(self, event=None):
        selected = self.tree.selection()
        self.number = int(selected[0]) if selected else None
        row = self.report[self.group][self.number - 1] if self.number else None
        t = self.t
        self.owners.delete(0, "end")
        self.path.configure(state="normal")
        self.path.delete('1.0', 'end')
        self.owner_paths = []
        if not row:
            self.title.configure(text=t("No rows to review", "当前没有待查看条目"))
            self.tip.configure(text=t("Try Inventory or clear filters.", "可切换到资源清单，或清除筛选条件。"))
            self.badge.configure(text="SetScope")
        else:
            self.path.insert('1.0', row['target'])
            self.owner_paths = list(row["actors"])
            if "rule" in row:
                self.title.configure(text=row["title_zh" if self.zh else "title"])
                self.tip.configure(text=row["action_zh" if self.zh else "action"])
                priority = t("Review", "优先复查") if row["priority"] == "review" else t("Note", "提示")
                self.badge.configure(text=f"{row['rule']}    /    {priority}    ·    {t(*STATUS[row['status']])}",
                                     fg=ORANGE if row["priority"] == "review" else MINT)
            else:
                self.badge.configure(text=t(*NAMES[kind(row)]), fg=MINT)
                self.title.configure(text=display_name(row, self.report)[:58])
                self.tip.configure(text=evidence(row, self.zh))
            self.owners.insert("end", *[self.report["actors"][k]["label"] for k in self.owner_paths])
        self.path.configure(state="disabled")
        n = len(self.owner_paths)
        self.pick_all.configure(text=t(f"Select actors ({n})", f"在关卡选中 ({n})"), state="normal" if n else "disabled")
        self.browse_button.configure(state="normal" if row and has_asset(row) else "disabled")

    def select_one(self, event=None):
        if self.owners.curselection():
            self.select(self.owner_paths[self.owners.curselection()[0]])

    def select(self, owner=None):
        if not self.number or self.busy:
            return
        try:
            n = self.actions.select(self.group, self.number, self.report["session"], owner)
            self.notice(self.t(f"Selected {n}. Press F in the viewport to frame.", f"已选中 {n} 个 Actor。在视口按 F 聚焦。"))
        except Exception as exc:
            self.notice(self.t("Rescan the current level. ", "请重新扫描当前关卡。") + str(exc), True)

    def browse(self):
        if self.number and not self.busy:
            try:
                self.actions.browse(self.group, self.number, self.report["session"])
                self.notice(self.t("Check the Content Browser.", "请查看内容浏览器中的选中资源。"))
            except Exception as exc:
                self.notice(exc, True)

    def open_report(self, folder=False):
        if self.page:
            try:
                self.actions.open_report(self.page, folder)
            except Exception as exc:
                self.notice(exc, True)
