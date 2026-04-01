from __future__ import annotations

import json
import random
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

from autocut.engine import make_plan, seconds_from_frames
from autocut.models import ActionMode, AudioMode, OutputSnapshot, OrderMode, Settings, SourceMode
from autocut.presets import PresetStore
from autocut.resolve_bridge import ApplyResult, ResolveBridge


class AutoCutApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("DaVinci AutoCut")
        self.geometry("1500x920")
        self.minsize(1280, 820)

        self.bridge = ResolveBridge()
        self.preset_store = PresetStore(Path(__file__).resolve().parent.parent / "presets.json")
        self.last_plan = None
        self.last_signature = ""
        self.undo_snapshot: OutputSnapshot | None = None
        self.redo_snapshot: OutputSnapshot | None = None
        self.redo_pending = False
        self.source_tracks: dict[str, int] = {}

        self.status_var = tk.StringVar(value="Connect to Resolve to begin.")
        self.preset_var = tk.StringVar(value="")
        self.source_mode_var = tk.StringVar(value=SourceMode.TIMELINE.value)
        self.track_var = tk.StringVar(value="1")
        self.folder_var = tk.StringVar(value="")
        self.action_var = tk.StringVar(value=ActionMode.NARRATIVE.value)
        self.order_var = tk.StringVar(value=OrderMode.CHRONOLOGICAL.value)
        self.audio_var = tk.StringVar(value=AudioMode.LINKED.value)
        self.seed_var = tk.StringVar(value="2")
        self.target_var = tk.StringVar(value="23.0")
        self.intro_seconds_var = tk.StringVar(value="2.5")
        self.intro_slices_var = tk.StringVar(value="12")
        self.ramp_start_var = tk.StringVar(value="1.2")
        self.ramp_end_var = tk.StringVar(value="0.25")
        self.final_var = tk.StringVar(value="2.0")
        self.max_slices_var = tk.StringVar(value="1")
        self.min_skip_var = tk.StringVar(value="2.0")
        self.max_skip_var = tk.StringVar(value="6.15")
        self.min_jump_var = tk.StringVar(value="1.0")
        self.max_jump_var = tk.StringVar(value="20.0")
        self.fixed_slice_var = tk.StringVar(value="1.0")
        self.section_var = tk.StringVar(value="12.0")
        self.output_video_var = tk.StringVar(value="AutoCut V1")
        self.output_audio_var = tk.StringVar(value="AutoCut V1 Audio")

        self._build_ui()
        self.refresh_presets()
        self.refresh_resolve()

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=0)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        controls_shell = ttk.Frame(self, padding=(14, 14, 10, 14))
        controls_shell.grid(row=0, column=0, sticky="nsew")
        controls_shell.columnconfigure(0, weight=1)
        controls_shell.rowconfigure(0, weight=1)

        controls_container = ttk.Frame(controls_shell)
        controls_container.grid(row=0, column=0, sticky="nsew")
        controls_container.columnconfigure(0, weight=1)
        controls_container.rowconfigure(0, weight=1)

        canvas_background = ttk.Style(self).lookup("TFrame", "background") or self.cget("bg")
        self.controls_canvas = tk.Canvas(controls_container, highlightthickness=0, borderwidth=0, background=canvas_background)
        controls_scrollbar = ttk.Scrollbar(controls_container, orient="vertical", command=self.controls_canvas.yview)
        self.controls_canvas.configure(yscrollcommand=controls_scrollbar.set)
        self.controls_canvas.grid(row=0, column=0, sticky="nsew")
        controls_scrollbar.grid(row=0, column=1, sticky="ns")

        controls = ttk.Frame(self.controls_canvas)
        self.controls_window = self.controls_canvas.create_window((0, 0), window=controls, anchor="nw")
        controls.columnconfigure(0, weight=1)

        controls.bind(
            "<Configure>",
            lambda event: self.controls_canvas.configure(scrollregion=self.controls_canvas.bbox("all")),
        )
        self.controls_canvas.bind(
            "<Configure>",
            lambda event: self.controls_canvas.itemconfigure(self.controls_window, width=event.width),
        )

        button_frame = ttk.Frame(controls_shell)
        button_frame.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        button_frame.columnconfigure(0, weight=1)
        button_frame.columnconfigure(1, weight=1)
        button_frame.columnconfigure(2, weight=1)
        button_frame.columnconfigure(3, weight=1)
        button_frame.columnconfigure(4, weight=1)
        button_frame.columnconfigure(5, weight=1)

        preview = ttk.Frame(self, padding=(0, 14, 14, 14))
        preview.grid(row=0, column=1, sticky="nsew")
        preview.columnconfigure(0, weight=1)
        preview.rowconfigure(1, weight=3)
        preview.rowconfigure(2, weight=2)

        preset_frame = ttk.LabelFrame(controls, text="Presets", padding=10)
        preset_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        preset_frame.columnconfigure(0, weight=1)

        self.preset_combo = ttk.Combobox(preset_frame, textvariable=self.preset_var, state="readonly")
        self.preset_combo.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ttk.Button(preset_frame, text="Load", command=self.load_preset).grid(row=0, column=1, padx=(0, 6))
        ttk.Button(preset_frame, text="Save As", command=self.save_preset).grid(row=0, column=2, padx=(0, 6))
        ttk.Button(preset_frame, text="Delete", command=self.delete_preset).grid(row=0, column=3)

        source_frame = ttk.LabelFrame(controls, text="Source", padding=10)
        source_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        source_frame.columnconfigure(1, weight=1)

        ttk.Label(source_frame, text="Mode").grid(row=0, column=0, sticky="w")
        self.source_mode_combo = ttk.Combobox(
            source_frame,
            textvariable=self.source_mode_var,
            state="readonly",
            values=[SourceMode.TIMELINE.value, SourceMode.MEDIA_POOL.value],
        )
        self.source_mode_combo.grid(row=0, column=1, sticky="ew")
        self.source_mode_combo.bind("<<ComboboxSelected>>", lambda _event: self.update_field_states())

        ttk.Label(source_frame, text="Timeline Track").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.track_combo = ttk.Combobox(source_frame, textvariable=self.track_var, state="readonly")
        self.track_combo.grid(row=1, column=1, sticky="ew", pady=(8, 0))

        ttk.Label(source_frame, text="Media Bin").grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.folder_combo = ttk.Combobox(source_frame, textvariable=self.folder_var, state="readonly")
        self.folder_combo.grid(row=2, column=1, sticky="ew", pady=(8, 0))

        action_frame = ttk.LabelFrame(controls, text="Action", padding=10)
        action_frame.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        action_frame.columnconfigure(1, weight=1)

        ttk.Label(action_frame, text="Mode").grid(row=0, column=0, sticky="w")
        self.action_combo = ttk.Combobox(
            action_frame,
            textvariable=self.action_var,
            state="readonly",
            values=[
                ActionMode.NARRATIVE.value,
                ActionMode.SHUFFLE_ASSEMBLY.value,
                ActionMode.FIXED_LENGTH.value,
            ],
        )
        self.action_combo.grid(row=0, column=1, sticky="ew")
        self.action_combo.bind("<<ComboboxSelected>>", lambda _event: self.update_field_states())

        ttk.Label(action_frame, text="Order").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.order_combo = ttk.Combobox(
            action_frame,
            textvariable=self.order_var,
            state="readonly",
            values=[OrderMode.CHRONOLOGICAL.value, OrderMode.SHUFFLE.value],
        )
        self.order_combo.grid(row=1, column=1, sticky="ew", pady=(8, 0))

        ttk.Label(action_frame, text="Audio").grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.audio_combo = ttk.Combobox(
            action_frame,
            textvariable=self.audio_var,
            state="readonly",
            values=[AudioMode.LINKED.value, AudioMode.VIDEO_ONLY.value],
        )
        self.audio_combo.grid(row=2, column=1, sticky="ew", pady=(8, 0))

        ttk.Label(action_frame, text="Seed").grid(row=3, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(action_frame, textvariable=self.seed_var).grid(row=3, column=1, sticky="ew", pady=(8, 0))
        ttk.Button(action_frame, text="Randomize Seed", command=self.randomize_seed).grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        narrative_frame = ttk.LabelFrame(controls, text="Narrative Cut", padding=10)
        narrative_frame.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        narrative_frame.columnconfigure(1, weight=1)
        self.narrative_widgets: list[tk.Widget] = []

        self._add_field(narrative_frame, 0, "Target Seconds", self.target_var, self.narrative_widgets)
        self._add_field(narrative_frame, 1, "Intro Seconds", self.intro_seconds_var, self.narrative_widgets)
        self._add_field(narrative_frame, 2, "Intro Slices", self.intro_slices_var, self.narrative_widgets)
        self._add_field(narrative_frame, 3, "Ramp Start Seconds", self.ramp_start_var, self.narrative_widgets)
        self._add_field(narrative_frame, 4, "Ramp End Seconds", self.ramp_end_var, self.narrative_widgets)
        self._add_field(narrative_frame, 5, "Final Hold Seconds", self.final_var, self.narrative_widgets)
        self._add_field(narrative_frame, 6, "Max Slices Per Clip", self.max_slices_var, self.narrative_widgets)
        self._add_field(narrative_frame, 7, "Min Skip Seconds", self.min_skip_var, self.narrative_widgets)
        self._add_field(narrative_frame, 8, "Max Skip Seconds", self.max_skip_var, self.narrative_widgets)
        self._add_field(narrative_frame, 9, "Min Jump Seconds", self.min_jump_var, self.narrative_widgets)
        self._add_field(narrative_frame, 10, "Max Jump Seconds", self.max_jump_var, self.narrative_widgets)

        utility_frame = ttk.LabelFrame(controls, text="Utility Actions", padding=10)
        utility_frame.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        utility_frame.columnconfigure(1, weight=1)
        self.utility_widgets: list[tk.Widget] = []

        self._add_field(utility_frame, 0, "Section Seconds", self.section_var, self.utility_widgets)
        self._add_field(utility_frame, 1, "Fixed Slice Seconds", self.fixed_slice_var, self.utility_widgets)

        output_frame = ttk.LabelFrame(controls, text="Output Tracks", padding=10)
        output_frame.grid(row=5, column=0, sticky="ew")
        output_frame.columnconfigure(1, weight=1)
        self._add_field(output_frame, 0, "Video Track Name", self.output_video_var)
        self._add_field(output_frame, 1, "Audio Track Name", self.output_audio_var)

        ttk.Button(button_frame, text="Refresh Resolve", command=self.refresh_resolve).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(button_frame, text="Refresh Sources", command=self.refresh_sources).grid(row=0, column=1, sticky="ew", padx=(0, 6))
        ttk.Button(button_frame, text="Preview", command=self.preview_plan).grid(row=0, column=2, sticky="ew", padx=(0, 6))
        ttk.Button(button_frame, text="Apply", command=self.apply_plan).grid(row=0, column=3, sticky="ew", padx=(0, 6))
        ttk.Button(button_frame, text="Undo", command=self.undo_apply).grid(row=0, column=4, sticky="ew", padx=(0, 6))
        ttk.Button(button_frame, text="Redo", command=self.redo_apply).grid(row=0, column=5, sticky="ew")

        status = ttk.Label(self, textvariable=self.status_var, anchor="w", padding=(14, 0, 14, 10))
        status.grid(row=1, column=0, columnspan=2, sticky="ew")

        ttk.Label(preview, text="Preview", style="Heading.TLabel").grid(row=0, column=0, sticky="w")
        tree_frame = ttk.Frame(preview)
        tree_frame.grid(row=1, column=0, sticky="nsew")
        tree_frame.columnconfigure(0, weight=1)
        tree_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            tree_frame,
            columns=("index", "clip", "source", "duration", "record", "note"),
            show="headings",
            height=24,
        )
        for key, text, width in (
            ("index", "#", 42),
            ("clip", "Clip", 320),
            ("source", "Source In/Out", 240),
            ("duration", "Duration", 110),
            ("record", "Timeline At", 110),
            ("note", "Note", 110),
        ):
            self.tree.heading(key, text=text)
            self.tree.column(key, width=width, anchor="w")
        tree_y_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        tree_x_scroll = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=tree_y_scroll.set, xscrollcommand=tree_x_scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        tree_y_scroll.grid(row=0, column=1, sticky="ns")
        tree_x_scroll.grid(row=1, column=0, sticky="ew")

        summary_frame = ttk.LabelFrame(preview, text="Summary", padding=10)
        summary_frame.grid(row=2, column=0, sticky="nsew", pady=(10, 0))
        summary_frame.columnconfigure(0, weight=1)
        summary_frame.rowconfigure(0, weight=1)
        self.summary = tk.Text(summary_frame, wrap="word", height=14)
        summary_scroll = ttk.Scrollbar(summary_frame, orient="vertical", command=self.summary.yview)
        self.summary.configure(yscrollcommand=summary_scroll.set)
        self.summary.grid(row=0, column=0, sticky="nsew")
        summary_scroll.grid(row=0, column=1, sticky="ns")

        self.style = ttk.Style(self)
        self.style.configure("Heading.TLabel", font=("TkDefaultFont", 14, "bold"))
        self.update_field_states()

    def _add_field(
        self,
        parent: ttk.LabelFrame,
        row: int,
        label: str,
        variable: tk.StringVar,
        widget_bucket: list[tk.Widget] | None = None,
    ) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=(0 if row == 0 else 8, 0))
        entry = ttk.Entry(parent, textvariable=variable)
        entry.grid(row=row, column=1, sticky="ew", pady=(0 if row == 0 else 8, 0))
        if widget_bucket is not None:
            widget_bucket.append(entry)

    def update_field_states(self) -> None:
        source_mode = self.source_mode_var.get()
        action_mode = self.action_var.get()
        self.track_combo.configure(state="readonly" if source_mode == SourceMode.TIMELINE.value else "disabled")
        self.folder_combo.configure(state="readonly" if source_mode == SourceMode.MEDIA_POOL.value else "disabled")
        narrative_state = "normal" if action_mode == ActionMode.NARRATIVE.value else "disabled"
        utility_state = "normal" if action_mode in {ActionMode.SHUFFLE_ASSEMBLY.value, ActionMode.FIXED_LENGTH.value} else "disabled"
        fixed_state = "normal" if action_mode == ActionMode.FIXED_LENGTH.value else "disabled"

        for widget in self.narrative_widgets:
            widget.configure(state=narrative_state)
        for widget in self.utility_widgets:
            widget.configure(state=utility_state)
        if self.utility_widgets:
            self.utility_widgets[1].configure(state=fixed_state)
        self.order_combo.configure(state="readonly")

    def refresh_presets(self) -> None:
        names = sorted(self.preset_store.all().keys(), key=str.lower)
        self.preset_combo.configure(values=names)
        if names and not self.preset_var.get():
            self.preset_var.set(names[0])

    def refresh_resolve(self) -> None:
        try:
            self.last_plan = None
            self.last_signature = ""
            self.undo_snapshot = None
            self.redo_snapshot = None
            self.redo_pending = False
            self.bridge.refresh()
            self.refresh_sources()
            self.status_var.set(f'Connected to Resolve timeline "{self.bridge.timeline_name()}".')
        except Exception as exc:
            self.status_var.set(str(exc))
            self.render_summary(str(exc))

    def refresh_sources(self) -> None:
        try:
            self.last_plan = None
            self.last_signature = ""
            self.undo_snapshot = None
            self.redo_snapshot = None
            self.redo_pending = False
            self.bridge.refresh()
            tracks = self.bridge.list_video_tracks()
            self.source_tracks = {self._format_track_label(index, name): index for index, name in tracks}
            track_labels = list(self.source_tracks.keys())
            self.track_combo.configure(values=track_labels)
            if track_labels and self.track_var.get() not in track_labels:
                self.track_var.set(track_labels[0])

            folders = self.bridge.list_media_folders()
            self.folder_combo.configure(values=folders)
            if folders and self.folder_var.get() not in folders:
                self.folder_var.set(folders[0])
        except Exception as exc:
            self.status_var.set(str(exc))
            self.render_summary(str(exc))

    def load_preset(self) -> None:
        name = self.preset_var.get().strip()
        if not name:
            return
        settings = self.preset_store.get(name)
        if not settings:
            messagebox.showerror("Preset Missing", f'Could not find preset "{name}".')
            return
        self.set_settings(settings)
        self.status_var.set(f'Loaded preset "{name}".')

    def save_preset(self) -> None:
        try:
            settings = self.collect_settings()
        except Exception as exc:
            messagebox.showerror("Invalid Settings", str(exc))
            return

        name = simpledialog.askstring("Save Preset", "Preset name:", parent=self)
        if not name:
            return
        self.preset_store.save(name.strip(), settings)
        self.refresh_presets()
        self.preset_var.set(name.strip())
        self.status_var.set(f'Saved preset "{name.strip()}".')

    def delete_preset(self) -> None:
        name = self.preset_var.get().strip()
        if not name:
            return
        try:
            self.preset_store.delete(name)
        except KeyError:
            messagebox.showerror("Preset Locked", "Built-in presets cannot be deleted.")
            return
        self.refresh_presets()
        self.status_var.set(f'Deleted preset "{name}".')

    def randomize_seed(self) -> None:
        self.seed_var.set(str(random.randint(1, 10_000_000)))
        self.status_var.set("Seed randomized.")

    def collect_settings(self) -> Settings:
        source_mode = SourceMode(self.source_mode_var.get())
        action_mode = ActionMode(self.action_var.get())
        order_mode = OrderMode(self.order_var.get())
        audio_mode = AudioMode(self.audio_var.get())

        track_label = self.track_var.get()
        source_track_index = self.source_tracks.get(track_label, 1)

        settings = Settings(
            source_mode=source_mode,
            source_track_index=source_track_index,
            source_folder_path=self.folder_var.get().strip(),
            action_mode=action_mode,
            order_mode=order_mode,
            audio_mode=audio_mode,
            seed=int(self.seed_var.get().strip()),
            target_seconds=float(self.target_var.get().strip()),
            intro_seconds=float(self.intro_seconds_var.get().strip()),
            intro_slices=int(self.intro_slices_var.get().strip()),
            ramp_start_seconds=float(self.ramp_start_var.get().strip()),
            ramp_end_seconds=float(self.ramp_end_var.get().strip()),
            final_seconds=float(self.final_var.get().strip()),
            max_slices_per_clip=int(self.max_slices_var.get().strip()),
            min_skip_seconds=float(self.min_skip_var.get().strip()),
            max_skip_seconds=float(self.max_skip_var.get().strip()),
            min_jump_seconds=float(self.min_jump_var.get().strip()),
            max_jump_seconds=float(self.max_jump_var.get().strip()),
            fixed_slice_seconds=float(self.fixed_slice_var.get().strip()),
            section_seconds=float(self.section_var.get().strip()),
            output_video_track_name=self.output_video_var.get().strip() or "AutoCut V1",
            output_audio_track_name=self.output_audio_var.get().strip() or "AutoCut V1 Audio",
        )
        return settings.normalized()

    def set_settings(self, settings: Settings) -> None:
        normalized = settings.normalized()
        self.source_mode_var.set(normalized.source_mode.value)
        self.action_var.set(normalized.action_mode.value)
        self.order_var.set(normalized.order_mode.value)
        self.audio_var.set(normalized.audio_mode.value)
        self.seed_var.set(str(normalized.seed))
        self.target_var.set(str(normalized.target_seconds))
        self.intro_seconds_var.set(str(normalized.intro_seconds))
        self.intro_slices_var.set(str(normalized.intro_slices))
        self.ramp_start_var.set(str(normalized.ramp_start_seconds))
        self.ramp_end_var.set(str(normalized.ramp_end_seconds))
        self.final_var.set(str(normalized.final_seconds))
        self.max_slices_var.set(str(normalized.max_slices_per_clip))
        self.min_skip_var.set(str(normalized.min_skip_seconds))
        self.max_skip_var.set(str(normalized.max_skip_seconds))
        self.min_jump_var.set(str(normalized.min_jump_seconds))
        self.max_jump_var.set(str(normalized.max_jump_seconds))
        self.fixed_slice_var.set(str(normalized.fixed_slice_seconds))
        self.section_var.set(str(normalized.section_seconds))
        self.output_video_var.set(normalized.output_video_track_name)
        self.output_audio_var.set(normalized.output_audio_track_name)
        if normalized.source_folder_path:
            self.folder_var.set(normalized.source_folder_path)
        for label, index in self.source_tracks.items():
            if index == normalized.source_track_index:
                self.track_var.set(label)
                break
        self.update_field_states()

    def preview_plan(self) -> None:
        self.last_plan = None
        self.last_signature = ""
        try:
            settings = self.collect_settings()
            self.bridge.refresh()
            fps = self.bridge.get_fps()
            source_clips = self.bridge.collect_source_clips(settings, fps)
            plan = make_plan(settings, source_clips, fps)
            self.last_plan = plan
            self.last_signature = self.settings_signature(settings)
            self.render_plan(plan)
            status = f"Preview ready: {len(plan.slices)} slices from {len(source_clips)} source clips."
            if plan.errors:
                status = plan.errors[0]
            self.status_var.set(status)
        except Exception as exc:
            self.render_summary(str(exc))
            self.status_var.set(str(exc))

    def apply_plan(self) -> None:
        self._apply_current_plan(confirm=True)

    def _apply_current_plan(self, confirm: bool) -> None:
        try:
            settings = self.collect_settings()
            signature = self.settings_signature(settings)
            if not self.last_plan or self.last_signature != signature:
                self.preview_plan()
            if not self.last_plan or not self.last_plan.can_apply:
                return

            if confirm:
                confirmed = messagebox.askyesno(
                    "Apply AutoCut",
                    "Clear and rebuild the AutoCut output tracks in the current Resolve timeline?",
                    parent=self,
                )
                if not confirmed:
                    return

            before_snapshot = self.bridge.capture_output_snapshot(
                settings.output_video_track_name,
                settings.output_audio_track_name,
            )
            result = self.bridge.apply_plan(self.last_plan.slices, settings)
            after_snapshot = self.bridge.capture_output_snapshot(
                settings.output_video_track_name,
                settings.output_audio_track_name,
            )
            self.undo_snapshot = before_snapshot
            self.redo_snapshot = after_snapshot
            self.redo_pending = False
            self.render_plan(self.last_plan, apply_result=result)
            message = f"Applied {result.appended_count} clips to video track {result.output_video_track_index}."
            if result.warnings:
                message = f"{message} {' '.join(result.warnings)}"
            self.status_var.set(message)
        except Exception as exc:
            self.render_summary(str(exc))
            self.status_var.set(str(exc))

    def undo_apply(self) -> None:
        try:
            if self.undo_snapshot is None:
                self.status_var.set("Nothing to undo yet.")
                return

            current_snapshot = self.bridge.capture_output_snapshot(
                self.undo_snapshot.video.track_name,
                self.undo_snapshot.audio.track_name if self.undo_snapshot.audio else "",
            )
            warnings = self.bridge.restore_output_snapshot(self.undo_snapshot)
            self.redo_snapshot = current_snapshot
            self.redo_pending = True
            message = "Restored the previous AutoCut output."
            if warnings:
                message = f"{message} {' '.join(warnings)}"
            self.status_var.set(message)
        except Exception as exc:
            self.render_summary(str(exc))
            self.status_var.set(str(exc))

    def redo_apply(self) -> None:
        try:
            if self.redo_pending and self.redo_snapshot is not None:
                current_snapshot = self.bridge.capture_output_snapshot(
                    self.redo_snapshot.video.track_name,
                    self.redo_snapshot.audio.track_name if self.redo_snapshot.audio else "",
                )
                warnings = self.bridge.restore_output_snapshot(self.redo_snapshot)
                self.undo_snapshot = current_snapshot
                self.redo_pending = False
                message = "Redid the last AutoCut output."
                if warnings:
                    message = f"{message} {' '.join(warnings)}"
                self.status_var.set(message)
                return

            self._apply_current_plan(confirm=False)
        except Exception as exc:
            self.render_summary(str(exc))
            self.status_var.set(str(exc))

    def render_plan(self, plan, apply_result: ApplyResult | None = None) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        for idx, clip in enumerate(plan.slices, start=1):
            self.tree.insert(
                "",
                "end",
                values=(
                    idx,
                    clip.clip_name,
                    f"{clip.start_frame}-{clip.end_frame}",
                    f"{seconds_from_frames(clip.duration_frames, plan.fps):.2f}s",
                    f"{seconds_from_frames(clip.record_frame, plan.fps):.2f}s",
                    clip.note,
                ),
            )

        lines = [
            f"Action: {plan.action_mode.value}",
            f"Source clips found: {plan.source_count}",
            f"Planned slices: {len(plan.slices)}",
            f"Built duration: {plan.used_seconds:.2f}s at {plan.fps:.2f} fps",
        ]
        requested = plan.settings_snapshot.get("target_seconds") or plan.settings_snapshot.get("section_seconds")
        if requested is not None:
            lines.append(f"Requested duration: {float(requested):.2f}s")
        if apply_result:
            lines.append(f"Applied clips: {apply_result.appended_count}")
            lines.append(f"Apply mode: {apply_result.applied_mode}")
            lines.append(f"Output video track: {apply_result.output_video_track_index}")
            lines.append(f"Timeline start frame: {apply_result.timeline_start_frame}")
            if apply_result.output_audio_track_index is not None:
                lines.append(f"Output audio track: {apply_result.output_audio_track_index}")
            if apply_result.fallback_timeline_name:
                lines.append(f"Fallback timeline: {apply_result.fallback_timeline_name}")
            lines.extend(f"Warning: {warning}" for warning in apply_result.warnings)
        lines.extend(f"Warning: {warning}" for warning in plan.warnings)
        lines.extend(f"Error: {error}" for error in plan.errors)
        lines.append("")
        lines.append("Settings Snapshot:")
        lines.append(json.dumps(plan.settings_snapshot, indent=2, sort_keys=True))
        self.render_summary("\n".join(lines))

    def render_summary(self, text: str) -> None:
        self.summary.configure(state="normal")
        self.summary.delete("1.0", "end")
        self.summary.insert("1.0", text)
        self.summary.configure(state="disabled")

    def settings_signature(self, settings: Settings) -> str:
        return json.dumps(settings.to_dict(), sort_keys=True)

    def _format_track_label(self, index: int, name: str) -> str:
        return f"{index}: {name}"


def main() -> None:
    app = AutoCutApp()
    app.mainloop()
