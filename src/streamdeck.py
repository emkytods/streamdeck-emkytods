import customtkinter as ctk

import small_screen
from background import BackgroundManager
from deck_widgets import KnobCanvas, SliderCard, bind_move, resolve_bg, MODE_VALUE
from theme import T, install_button_fix, install_label_wrap, install_light_palette, install_text_wrap, normalize as normalize_theme

install_light_palette(ctk)
install_button_fix(ctk)
install_text_wrap(ctk)
install_label_wrap(ctk)
small_screen.install(ctk)
import ctypes
import datetime
import json
from copy import deepcopy
import tkinter as tk
from tkinter import filedialog, colorchooser, messagebox, simpledialog
from PIL import Image, ImageDraw, ImageFont
import os
import sys
import threading
import time
import tkinter.font as tkfont
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
import keyboard as global_keyboard

from text_fit import fit_text
from build_exe import open_builder
import detection
from macro_flow import (
    CONTROL_TYPES,
    apply_text_variable,
    block_errors,
    validate_text_variable,
    MacroState,
    parse_duration,
    conflicting_globals,
    format_globals_for_display,
    remove_conflicting_globals,
    parse_globals,
    serialize_globals,
    run_control_step,
    validate_control_step,
    delay_error,
    step_delay,
    is_toggle_macro,
    macro_execution_outcome,
    running_macro_action,
)
from folders import (
    MAX_DEPTH,
    export_folder_payload,
    prepare_import,
    clear_hotkeys,
    count_buttons,
    duplicate_button_data,
    depth_of_subtree,
    disable_triggers,
    search_buttons,
    first_slot,
    folder_names,
    free_slot,
    hash_password,
    is_folder,
    is_locked,
    locked_on_path,
    movable_folders,
    breadcrumb_parts,
    archive_restore_slot,
    button_at as folders_button_at,
    grid_size,
    parent_folder_name,
    verify_password,
    remap_tree,
    resolve_current,
    resolve,
    walk,
)
import hotkeys
import i18n
import logs
import triggers as trigger_logic
from live_info import expand_live, has_live_tokens
import knob as knob_logic
from app_status import status_text
from app_windows import (
    open_execution_log as open_execution_log_window,
    open_profiles as open_profiles_window,
    open_settings as open_settings_window,
)
from app_ui_helpers import adjust_hover_color, blend_app_colors, shrink_round_padding
from app_paths import detection_images_directory, icons_directory
from app_data_helpers import (
    append_execution_entry,
    append_history,
    execution_log_text,
    execution_log_status,
    execution_log_export_message,
    history_restore_state,
    history_snapshot,
    profile_menu_state,
    profile_switch_action,
    context_menu_actions,
    button_editor_defaults,
    option_code,
    parse_grid_size,
    settings_status,
    button_editor_common_data,
    button_editor_kind,
    button_editor_title,
    editor_location_text,
    button_editor_name_placeholder,
    hotkey_conflict_names,
    apply_editor_control_type,
    apply_editor_folder_action,
    apply_editor_action_data,
    editor_text_size,
    registerable_button_hotkeys,
)
from app_layout import (
    grid_button_size,
    grid_cell,
    editor_preview_size,
    next_zoom_step,
    normalized_ui_zoom,
    sidebar_width,
    wants_compact,
)
from drop_actions import (
    button_from_path as build_dropped_button,
    decode_dropped_paths,
    dropped_destination,
)
from profile_safety import count_risky_steps
from step_editor import StepListEditor
from trigger_editor import TriggerListEditor
from action_catalog import (
    upgrade_action,
    action_value_optional,
    action_definition,
    action_needs_value,
    action_label,
)
from config import (
    CONFIG_FILE,
    APP_NAME,
    APP_CREATOR,
    APP_VERSION,
    BUTTON_HEIGHT,
    BUTTON_WIDTH,
    DEFAULT_COLUMNS,
    DEFAULT_ROWS,
    activate_profile,
    create_default_config,
    create_profile,
    delete_profile,
    duplicate_profile,
    ensure_profiles,
    load_config,
    prepare_data_folder,
    profile_is_dirty,
    save_active_profile,
    SIDEBAR_DEFAULT_WIDTH,
    SIDEBAR_MAX_WIDTH,
    SIDEBAR_MIN_WIDTH,
    ZOOM_STEPS,
    export_profile,
    import_profile,
    rename_profile,
    save_config
)
from system_actions import (
    activate_previous_window,
    auto_click,
    check_program,
    hold_mouse_button,
    move_mouse,
    move_mouse_to,
    parse_mouse_move,
    parse_point,
    parse_scroll,
    scroll_mouse,
    parse_click_timing,
    release_held_mouse_buttons,
    confirm_action,
    is_autostart_enabled,
    clipboard_transform,
    close_window,
    empty_recycle_bin,
    expand_tokens,
    file_operation,
    notify,
    parse_key_delay,
    parse_random_range,
    show_desktop,
    speak,
    wait_random,
    wait_until,
    extract_icon,
    focus_window,
    get_clipboard_text,
    get_cursor_position,
    process_names,
    resolve_program,
    window_titles,
    kill_process,
    play_sound,
    run_command,
    screen_off,
    set_dark_mode,
    snap_window,
    mouse_click,
    mouse_drag,
    wait_frames,
    key_hold,
    key_repeat,
    virtual_desktop,
    parse_frames,
    parse_key_hold,
    parse_key_repeat,
    mouse_button_event,
    key_event,
    parse_drag,
    power_action,
    set_autostart,
    show_message,
    launch_program,
    change_system_volume,
    change_brightness,
    clear_clipboard,
    control_active_window,
    lock_windows,
    open_recycle_bin,
    open_windows_folder,
    move_foreground_window_to_next_screen,
    open_url,
    open_folder,
    open_windows_tool,
    record_screen,
    parse_video_duration,
    clean_temp,
    windows_defender,
    system_info,
    network_action,
    get_screen_options,
    save_screenshot,
    set_clipboard_text,
    send_media_key,
    toggle_bluetooth,
    toggle_microphones,
    toggle_system_mute,
    run_detection_step,
    wait_screen_change,
    wait_screen_stable,
    wait_file,
    move_mouse_to_window,
    type_text,
    send_hotkey,
)


RAIL_WIDTH = 54            # small screen mode icon bar
COMPACT_WIDTH = 1000       # below this (width or height < 650): automatic small screen mode
COMPACT_HEIGHT = 650


# ============================================================
# MAIN APPLICATION
# ============================================================

# Detection actions -> detection type of the `detection` module
DETECTION_ACTIONS = {
    "wait_image": "image",
    "wait_text": "text",
    "wait_color": "color",
    "wait_window": "window",
    "wait_process": "process",
    "wait_sound": "sound",
}


from system_actions import get_monitor_rectangles


class StreamDeckApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title(APP_NAME)
        self.geometry("1150x740")
        self.minsize(780, 520)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        prepare_data_folder()
        self.config_data = ensure_profiles(load_config())
        ctk.set_appearance_mode(normalize_theme(self.config_data.get("theme", "dark")))
        self.background = BackgroundManager(self)
        self.after(250, lambda: self.background.configure(self.config_data.get("background")))
        i18n.set_language(self.config_data.get("language", "fr"))  # before any widget is created
        self.language = i18n.get_language()

        # First launch only: create the default config.
        # (Before, an empty active profile overwrote ALL profiles at startup.)
        if not os.path.exists(CONFIG_FILE):
            save_config(self.config_data)

        self.button_widgets = {}
        self.slot_widgets = {}
        self.loaded_images = {}

        self.drag_index = None
        self.drag_moved = False
        self.suppress_next_click = False

        self.selected_index = None

        self.registered_hotkeys = []
        self.execution_log = []
        self.sidebar_hidden = False
        self.compact = False       # small screen mode
        self.drawer_open = False   # side menu opened over the grid (small screen mode)
        self.rail = None
        self.cell_gap = 12         # margin around each button (reduced in small screen mode)
        self.stop_event = threading.Event()
        self.active_macro_thread = None
        self.search_window = None
        self.unlocked_folders = set()
        self.shared_variables = dict(self.config_data.get("global_variables", {}))
        self._hotkey_last = {}
        self._keyboard_layout = None
        self.current_state = None  # MacroState of the running macro (variables for {var:name})
        self.active_toggle_key = None  # (folder path, slot) of the active "toggle" button
        self.current_path = []  # keys of the folders opened from home
        self._image_cache = {}

        self.protocol("WM_DELETE_WINDOW", self.on_close)

        try:
            saved_width = int(self.config_data.get("sidebar_width", SIDEBAR_DEFAULT_WIDTH))
        except (TypeError, ValueError):
            saved_width = SIDEBAR_DEFAULT_WIDTH
        self.sidebar_width = max(SIDEBAR_MIN_WIDTH, min(SIDEBAR_MAX_WIDTH, saved_width))
        self.splitter_dragging = False
        self.button_width = BUTTON_WIDTH
        self.button_height = BUTTON_HEIGHT
        self._font_cache = {}
        self._measure_fonts = {}
        self._resize_job = None
        self._save_job = None
        self._last_grid_size = None

        self.build_interface()
        self._restore_screen()
        small_screen.follow(self)
        if self.config_data.get("fullscreen"):
            self.after(500, lambda: small_screen.set_fullscreen(self, True))
        self.after(50, self.update_compact)
        self.after(100, self.refresh_grid)
        self.register_all_hotkeys()
        # Keyboard navigation in folders (only when the main window has focus)
        self.bind("<Escape>", self.go_back)
        self.bind("<Alt-Left>", self.go_back)
        self.setup_file_drop()
        self.reset_history()
        self.start_trigger_scheduler()
        self.bind("<Control-z>", lambda _e: self.undo())
        self.bind("<Control-y>", lambda _e: self.redo())
        self.bind("<Control-Shift-Z>", lambda _e: self.redo())
        self.bind("<Control-f>", lambda _e: self.open_search())

    # --------------------------------------------------------
    # INTERFACE
    # --------------------------------------------------------

    # --------------------------------------------------------
    # INTERFACE
    # --------------------------------------------------------

    def _ui_scaling(self):
        try:
            return ctk.ScalingTracker.get_widget_scaling(self) or 1.0
        except Exception:
            return 1.0

    def _ctk_font(self, size):
        font = self._font_cache.get(size)
        if font is None:
            font = ctk.CTkFont(size=size, weight="bold")
            self._font_cache[size] = font
        return font

    def _font_for_size(self, size):
        """(measure in px, line height in px) in the CTk button unit. The measuring font is in pixels
        (negative size), like the one CustomTkinter really applies to buttons."""
        measure_font = self._measure_fonts.get(size)
        if measure_font is None:
            measure_font = tkfont.Font(
                family=self._ctk_font(size).cget("family"),
                size=-size,
                weight="bold"
            )
            self._measure_fonts[size] = measure_font
        return measure_font.measure, measure_font.metrics("linespace") + 2

    def _schedule_config_save(self):
        if self._save_job is not None:
            self.after_cancel(self._save_job)
        self._save_job = self.after(600, self._flush_config_save)

    def _flush_config_save(self):
        self._save_job = None
        save_config(self.config_data)

    def build_interface(self):

        # Main layout: sidebar | separator | control area
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=0)
        self.grid_columnconfigure(2, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ---------------- SIDEBAR ----------------

        self.sidebar = ctk.CTkFrame(
            self,
            width=self.sidebar_width,
            corner_radius=0,
            fg_color=T("#111827")
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.pack_propagate(False)

        self.brand_labels = []
        self.brand_labels.append(ctk.CTkLabel(
            self.sidebar,
            text="STREAMDECK",
            font=ctk.CTkFont(size=23, weight="bold"),
            text_color=T("#60A5FA", "text")
        ))
        self.brand_labels[0].pack(pady=(26, 0))

        self.brand_labels.append(ctk.CTkLabel(
            self.sidebar,
            text="EMKYTODS",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=T("#6B7280", "text")
        ))
        self.brand_labels[1].pack(pady=(0, 18))

        def side_button(text, command, style="secondary", **extra):
            colors = {
                "primary": {},
                "secondary": {"fg_color": "#1F2937", "hover_color": "#374151"},
                "danger": {"fg_color": "#7F1D1D", "hover_color": "#991B1B"}
            }[style]
            button = ctk.CTkButton(
                self.sidebar,
                text=text,
                height=40,
                corner_radius=10,
                command=command,
                **colors,
                **extra
            )
            button.pack(fill="x", padx=16, pady=5)
            return button

        self.add_button = side_button("＋  Nouveau bouton", self.add_new_button, "primary")
        self.add_folder_button = side_button("📁  Nouveau dossier", self.add_new_folder)
        self.import_folder_button = side_button("📥  Importer un dossier", self.import_folder)

        ctk.CTkLabel(
            self.sidebar,
            text="PROFIL ACTIF",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=T("#6B7280", "text"),
            anchor="w"
        ).pack(fill="x", padx=20, pady=(14, 0))

        self.profile_var = tk.StringVar(value=self.config_data.get("active_profile", ""))
        self.profile_menu = ctk.CTkOptionMenu(
            self.sidebar,
            values=list(self.config_data.get("profiles", {})) or [""],
            variable=self.profile_var,
            height=34,
            dynamic_resizing=False,
            command=self.on_profile_menu_selected
        )
        self.profile_menu.pack(fill="x", padx=16, pady=(4, 5))

        self.profile_button = side_button("☰  Gérer les profils", self.open_profiles)
        self.settings_button = side_button("⚙  Paramètres", self.open_settings)
        self.archive_button = side_button("▣  Archives", self.open_archive)
        self.log_button = side_button("▤  Journal", self.open_execution_log)
        self.help_button = side_button("❓  Aide / guide", self.open_help)
        self.stop_button = side_button(
            "■  Arrêter la macro", self.stop_macro, "danger", state="disabled"
        )

        tips = ctk.CTkFrame(self.sidebar, fg_color=T("#1F2937"), corner_radius=10)
        tips.pack(side="bottom", fill="x", padx=14, pady=16)
        ctk.CTkLabel(
            tips,
            text="Clic : exécuter\n"
                 "Clic droit : menu\n"
                 "Glisser : déplacer\n"
                 "Ctrl+molette : zoom",
            justify="left",
            anchor="w",
            font=ctk.CTkFont(size=11),
            text_color=T("#9CA3AF", "text")
        ).pack(padx=12, pady=10, anchor="w")

        # ---------------- RESIZABLE SEPARATOR ----------------

        self.splitter = ctk.CTkFrame(
            self,
            width=6,
            corner_radius=0,
            fg_color=T("#1F2937"),
            cursor="sb_h_double_arrow"
        )
        self.splitter.grid(row=0, column=1, sticky="ns")
        self.splitter.bind("<Enter>", lambda _e: self.splitter.configure(fg_color=T("#3B82F6")))
        self.splitter.bind("<Leave>", self._on_splitter_leave)
        self.splitter.bind("<B1-Motion>", self.drag_splitter)
        self.splitter.bind("<ButtonRelease-1>", self.finish_splitter_drag)
        self.splitter.bind(
            "<Double-Button-1>",
            lambda _e: self.set_sidebar_width(SIDEBAR_DEFAULT_WIDTH, save=True)
        )

        # ---------------- MAIN AREA ----------------

        self.main_frame = ctk.CTkFrame(
            self,
            corner_radius=0,
            fg_color=T("#0B1120")
        )
        self.main_frame.grid(row=0, column=2, sticky="nsew")
        self.main_frame.grid_rowconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(2, weight=0)
        self.main_frame.grid_columnconfigure(0, weight=1)

        self.header = ctk.CTkFrame(
            self.main_frame,
            height=80,
            fg_color="transparent"
        )
        self.header.grid(row=0, column=0, sticky="ew", padx=30, pady=(22, 8))
        self.header.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(
            self.header,
            text="Mon espace de contrôle",
            font=ctk.CTkFont(size=27, weight="bold"),
            text_color=T("#F9FAFB", "text")
        )
        self.title_label.grid(row=0, column=0, sticky="w")

        self.status_label = ctk.CTkLabel(
            self.header,
            text="● Système prêt",
            font=ctk.CTkFont(size=12),
            text_color=T("#4ADE80", "text")
        )
        self.status_label.grid(row=1, column=0, sticky="w", pady=(3, 0))

        self.path_bar = ctk.CTkFrame(self.header, fg_color="transparent")
        self.path_bar.grid(row=2, column=0, columnspan=4, sticky="w", pady=(10, 0))

        tools_frame = ctk.CTkFrame(self.header, fg_color=T("#1F2937"), corner_radius=8)
        self.tools_frame = tools_frame
        tools_frame.grid(row=0, column=1, rowspan=2, padx=(15, 0))
        tool_style = {
            "fg_color": "transparent", "hover_color": ("#D1D5DB", "#374151"), "height": 38, "width": 48,
            "font": ctk.CTkFont(size=22), "text_color_disabled": "#4B5563",
        }
        self.search_button = ctk.CTkButton(
            tools_frame, text="🔍", command=self.open_search, **tool_style
        )
        self.search_button.pack(side="left", padx=(4, 0), pady=4)
        self.undo_button = ctk.CTkButton(
            tools_frame, text="↶", command=self.undo, **tool_style
        )
        self.undo_button.pack(side="left", pady=4)
        self.redo_button = ctk.CTkButton(
            tools_frame, text="↷", command=self.redo, **tool_style
        )
        self.redo_button.pack(side="left", pady=4)
        # In small screen mode the icon bar has its own full screen button.
        self.fullscreen_button = ctk.CTkButton(
            tools_frame, text="⛶", command=self.toggle_fullscreen, **tool_style
        )
        self.fullscreen_button.pack(side="left", padx=(0, 4), pady=4)

        zoom_frame = ctk.CTkFrame(self.header, fg_color=T("#1F2937"), corner_radius=8)
        self.zoom_frame = zoom_frame
        zoom_frame.grid(row=0, column=2, rowspan=2, padx=(10, 8))
        zoom_style = {"fg_color": "transparent", "hover_color": ("#D1D5DB", "#374151"), "height": 30}
        ctk.CTkButton(
            zoom_frame, text="−", width=32, command=lambda: self.change_zoom(-1), **zoom_style
        ).pack(side="left", padx=(4, 0), pady=4)
        self.zoom_label = ctk.CTkLabel(
            zoom_frame, text="Auto", width=58, font=ctk.CTkFont(size=12, weight="bold")
        )
        self.zoom_label.pack(side="left", pady=4)
        ctk.CTkButton(
            zoom_frame, text="+", width=32, command=lambda: self.change_zoom(1), **zoom_style
        ).pack(side="left", pady=4)
        self.zoom_fit_button = ctk.CTkButton(
            zoom_frame, text="⤢", width=32, command=lambda: self.set_zoom(None), **zoom_style
        )
        self.zoom_fit_button.pack(side="left", padx=(0, 4), pady=4)

        self.sidebar_toggle_button = ctk.CTkButton(
            self.header,
            text="×",
            width=38,
            height=34,
            corner_radius=8,
            fg_color=T("#1F2937"),
            hover_color=T("#374151"),
            command=self.toggle_sidebar
        )
        self.sidebar_toggle_button.grid(row=0, column=3, rowspan=2)

        self.grid_container = ctk.CTkScrollableFrame(
            self.main_frame,
            fg_color=T("#111827"),
            corner_radius=15
        )
        self.grid_container.grid(row=1, column=0, sticky="nsew", padx=30, pady=(8, 20))

        self.footer_label = ctk.CTkLabel(
            self.main_frame,
            text=f"{APP_NAME}  |  Version {APP_VERSION}  |  {APP_CREATOR}",
            font=ctk.CTkFont(size=10),
            text_color=T("#64748B", "text")
        )
        self.footer_label.grid(row=2, column=0, sticky="e", padx=30, pady=(0, 10))
        self.bind_all("<Button-1>", self._maybe_close_drawer, add="+")
        self.bind("<F11>", lambda _e: self.toggle_fullscreen())
        self.bind("<F1>", lambda _e: self.open_help())

        # The grid is recomputed when the window or the sidebar changes size
        self.main_frame.bind("<Configure>", self.on_grid_resize, add="+")
        self.bind_all("<Control-MouseWheel>", self.on_zoom_wheel)

    # --------------------------------------------------------
    # SIDEBAR / ZOOM
    # --------------------------------------------------------

    # --------------------------------------------------------
    # SMALL SCREEN MODE (Raspberry Pi 7", 800x480 / 1024x600)
    # --------------------------------------------------------

    def _wants_compact(self):
        mode = self.config_data.get("compact_mode", "auto")
        scaling = self._ui_scaling()
        area = small_screen.work_area(self)
        return wants_compact(
            mode,
            self.winfo_width(),
            self.winfo_height(),
            area[2] - area[0],
            area[3] - area[1],
            scaling,
            COMPACT_WIDTH,
            COMPACT_HEIGHT,
        )

    def _restore_screen(self):
        """Reopens on the screen used last time (if it is still plugged in)."""
        try:
            x, y = self.config_data["window_position"]
            if any(l <= x < r and top <= y < b for l, top, r, b in get_monitor_rectangles()):
                self.geometry(f"+{int(x)}+{int(y)}")
                self.update_idletasks()
        except (KeyError, TypeError, ValueError, OSError, AttributeError):
            pass

    def update_compact(self):
        """Enables / disables small screen mode according to the setting and the window size."""
        wanted = self._wants_compact()
        if wanted != self.compact:
            self.apply_compact(wanted)
            self.refresh_grid()

    def _ensure_rail(self):
        if self.rail is not None:
            return
        self.rail = ctk.CTkFrame(self, width=RAIL_WIDTH, corner_radius=0, fg_color=T("#111827"))
        self.rail.pack_propagate(False)
        style = {"width": 42, "height": 42, "corner_radius": 10, "font": ctk.CTkFont(size=18)}
        ctk.CTkButton(self.rail, text="≡", command=self.toggle_drawer,
                      fg_color=T("#1F2937"), hover_color=T("#374151"), **style).pack(padx=6, pady=(8, 10))
        for text, command, colors in (
            ("＋", self.add_new_button, {}),
            ("📁", self.add_new_folder, {"fg_color": T("#1F2937"), "hover_color": T("#374151")}),
            ("⚙", self.open_settings, {"fg_color": T("#1F2937"), "hover_color": T("#374151")}),
            ("❓", self.open_help, {"fg_color": T("#1F2937"), "hover_color": T("#374151")}),
            ("⛶", self.toggle_fullscreen, {"fg_color": T("#1F2937"), "hover_color": T("#374151")}),
        ):
            ctk.CTkButton(self.rail, text=text, command=command, **colors, **style).pack(padx=6, pady=3)
        self.rail_stop = ctk.CTkButton(
            self.rail, text="■", command=self.stop_macro, fg_color="#7F1D1D", hover_color="#991B1B",
            state=self.stop_button.cget("state"), **style
        )
        self.rail_stop.pack(side="bottom", padx=6, pady=8)

    def apply_compact(self, compact):
        self.compact = compact
        self.cell_gap = 4 if compact else 12
        self.close_drawer()
        if compact:
            self._ensure_rail()
            self.sidebar.grid_remove()
            self.splitter.grid_remove()
            self.rail.grid(row=0, column=0, sticky="ns")
            self.title_label.grid_remove()
            self.zoom_frame.grid_remove()
            self.sidebar_toggle_button.grid_remove()
            self.footer_label.grid_remove()
            self.header.grid_configure(padx=8, pady=(4, 0))
            self.path_bar.grid(row=0, column=0, columnspan=1, sticky="w", pady=0)
            self.status_label.grid_configure(pady=(2, 0))
            for button in (self.search_button, self.undo_button, self.redo_button):
                button.configure(width=36, height=28, font=ctk.CTkFont(size=16))
            self.tools_frame.grid_configure(padx=(8, 0))
            self.fullscreen_button.pack_forget()
            self.grid_container.grid_configure(padx=6, pady=(2, 6))
            self.grid_container.configure(corner_radius=8)
            self.status_label.configure(font=ctk.CTkFont(size=11))
        else:
            if self.rail is not None:
                self.rail.grid_remove()
            if not self.sidebar_hidden:
                self.sidebar.grid()
                self.splitter.grid()
            self.title_label.grid()
            self.zoom_frame.grid()
            self.sidebar_toggle_button.grid()
            self.footer_label.grid()
            self.header.grid_configure(padx=30, pady=(22, 8))
            self.path_bar.grid(row=2, column=0, columnspan=4, sticky="w", pady=(10, 0))
            self.status_label.grid_configure(pady=(3, 0))
            for button in (self.search_button, self.undo_button, self.redo_button):
                button.configure(width=48, height=38, font=ctk.CTkFont(size=22))
            self.tools_frame.grid_configure(padx=(15, 0))
            self.fullscreen_button.pack(side="left", padx=(0, 4), pady=4)
            self.grid_container.grid_configure(padx=30, pady=(8, 20))
            self.grid_container.configure(corner_radius=15)
            self.status_label.configure(font=ctk.CTkFont(size=12))

    def _build_drawer(self):
        """Small menu (profile, import, archives, log) opened over the grid; the other commands are
        already in the icon bar. Fits in 480 px of height."""
        self.drawer = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color=T("#111827"))
        self.drawer.pack_propagate(False)
        style = {"height": 38, "corner_radius": 10, "fg_color": T("#1F2937"), "hover_color": T("#374151")}
        ctk.CTkLabel(self.drawer, text="PROFIL ACTIF", font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=T("#6B7280", "text"), anchor="w").pack(fill="x", padx=14, pady=(14, 0))
        self.drawer_profile_menu = ctk.CTkOptionMenu(
            self.drawer, values=list(self.config_data.get("profiles", {})) or [""],
            variable=self.profile_var, height=36, dynamic_resizing=False,
            command=lambda name: (self.on_profile_menu_selected(name), self.close_drawer())
        )
        self.drawer_profile_menu.pack(fill="x", padx=12, pady=(4, 8))
        for text, command in (
            ("☰  Gérer les profils", self.open_profiles), ("📥  Importer un dossier", self.import_folder),
            ("▣  Archives", self.open_archive), ("▤  Journal", self.open_execution_log),
            ("Σ  Variables globales", self.show_global_variables),
        ):
            ctk.CTkButton(self.drawer, text=text, anchor="w",
                          command=lambda c=command: (self.close_drawer(), c()),
                          **style).pack(fill="x", padx=12, pady=3)

    def toggle_drawer(self):
        """Menu opened OVER the grid, next to the icon bar (small screen mode)."""
        if self.drawer_open:
            self.close_drawer()
            return
        if not self.compact:
            return
        if getattr(self, "drawer", None) is None:
            self._build_drawer()
        self.drawer.place(x=RAIL_WIDTH, y=0, relheight=1)
        self.drawer.lift()
        self.drawer_open = True

    def close_drawer(self):
        if self.drawer_open:
            self.drawer.place_forget()
            self.drawer_open = False

    def _maybe_close_drawer(self, event):
        if not self.drawer_open:
            return
        path = str(event.widget)
        inside = path.startswith(str(self.drawer)) or (
            self.rail is not None and path.startswith(str(self.rail))
        )
        if not inside:
            self.close_drawer()

    def open_background(self):
        from background_dialog import BackgroundDialog
        BackgroundDialog(self)

    def save_background_setting(self):
        save_config(self.config_data)
        self.status_label.configure(text="● Fond d'écran enregistré", text_color="#4ADE80")

    def open_help(self):
        """User guide (one window at a time)."""
        existing = getattr(self, "help_window", None)
        if existing is not None and existing.winfo_exists():
            existing.deiconify()
            existing.lift()
            existing.focus_force()
            return
        from help_guide import GuideWindow
        self.help_window = GuideWindow(self, compact=self.compact)

    def toggle_fullscreen(self):
        small_screen.set_fullscreen(self, not small_screen.is_fullscreen(self))

    def set_stop_state(self, state):
        self.stop_button.configure(state=state)
        if self.rail is not None:
            self.rail_stop.configure(state=state)

    def toggle_sidebar(self):
        self.sidebar_hidden = not self.sidebar_hidden
        if self.sidebar_hidden:
            self.sidebar.grid_remove()
            self.splitter.grid_remove()
            self.sidebar_toggle_button.configure(text="☰")
        else:
            self.sidebar.grid()
            self.splitter.grid()
            self.sidebar_toggle_button.configure(text="×")

    def set_sidebar_width(self, width, save=False):
        self.sidebar_width = sidebar_width(
            width,
            self.winfo_width(),
            self._ui_scaling(),
            SIDEBAR_MIN_WIDTH,
            SIDEBAR_MAX_WIDTH,
        )
        self.sidebar.configure(width=self.sidebar_width)
        self.config_data["sidebar_width"] = self.sidebar_width
        if save:
            self._schedule_config_save()

    def drag_splitter(self, event):
        self.splitter_dragging = True
        self.splitter.configure(fg_color=T("#3B82F6"))
        self.set_sidebar_width((event.x_root - self.sidebar.winfo_rootx()) / self._ui_scaling())

    def finish_splitter_drag(self, _event=None):
        self.splitter_dragging = False
        self.splitter.configure(fg_color=T("#1F2937"))
        self._schedule_config_save()

    def _on_splitter_leave(self, _event=None):
        if not self.splitter_dragging:
            self.splitter.configure(fg_color=T("#1F2937"))

    def get_zoom(self):
        """None = automatic (the grid fills the space), otherwise a factor."""
        return normalized_ui_zoom(
            self.config_data.get("ui_zoom", "auto"),
            ZOOM_STEPS,
        )

    def set_zoom(self, zoom):
        self.config_data["ui_zoom"] = "auto" if zoom is None else round(float(zoom), 2)
        self._schedule_config_save()
        self.refresh_grid()

    def change_zoom(self, direction):
        current = self.get_zoom()
        if current is None:
            # From "Auto", start from the size actually displayed
            current = min(
                self.button_width / BUTTON_WIDTH,
                self.button_height / BUTTON_HEIGHT
            )
        self.set_zoom(next_zoom_step(current, direction, ZOOM_STEPS))

    def on_zoom_wheel(self, event):
        self.change_zoom(1 if event.delta > 0 else -1)
        return "break"

    def update_zoom_label(self):
        zoom = self.get_zoom()
        self.zoom_label.configure(
            text="Auto" if zoom is None else f"{round(zoom * 100)} %"
        )
        self.zoom_fit_button.configure(
            fg_color=T("#2563EB") if zoom is None else "transparent"
        )

    def refresh_profile_menu(self):
        names, active = profile_menu_state(self.config_data)
        self.profile_menu.configure(values=names)
        if getattr(self, "drawer", None) is not None:
            self.drawer_profile_menu.configure(values=names)
        self.profile_var.set(active)

    def on_profile_menu_selected(self, name):
        self.switch_profile(name)
        self.refresh_profile_menu()

    # --------------------------------------------------------
    # FOLDERS / NAVIGATION
    # --------------------------------------------------------

    def icons_dir(self):
        """Folder of the automatically extracted program icons."""
        return icons_directory(CONFIG_FILE)

    def detection_images_dir(self):
        """Folder where "Capture from screen" saves the images to search for."""
        return detection_images_directory(CONFIG_FILE)

    def current_buttons(self):
        """Buttons of the displayed folder (or of home). A stale path goes back home."""
        buttons, valid_path = resolve_current(
            self.config_data["buttons"], self.current_path
        )
        self.current_path = valid_path
        return buttons

    def buttons_at(self, path):
        return resolve(self.config_data["buttons"], list(path))

    def button_at(self, path, index):
        return folders_button_at(self.config_data["buttons"], path, index)

    def total_slots(self):
        _rows, _columns, total_slots = grid_size(
            self.config_data, DEFAULT_ROWS, DEFAULT_COLUMNS
        )
        return total_slots

    def navigate(self, path):
        path = [str(key) for key in path]
        locked = locked_on_path(self.config_data["buttons"], path, self.unlocked_folders)
        while locked:
            walked, folder = locked
            password = simpledialog.askstring(
                "Dossier verrouillé",
                f"Mot de passe du dossier « {folder.get('name', 'Dossier')} » :",
                show="*", parent=self
            )
            if password is None:
                return
            if not verify_password(password, folder["password"]):
                messagebox.showwarning("Mot de passe incorrect", "Ce mot de passe n'est pas le bon.")
                return
            self.unlocked_folders.add(walked)
            locked = locked_on_path(self.config_data["buttons"], path, self.unlocked_folders)
        self.current_path = path
        # folders are locked again when leaving them
        self.unlocked_folders = {
            opened for opened in self.unlocked_folders if tuple(path[:len(opened)]) == opened
        }
        self.refresh_grid()

    def open_folder_at(self, index):
        self.navigate(self.current_path + [str(index)])

    def go_back(self, _event=None):
        if self.current_path:
            self.navigate(self.current_path[:-1])

    def refresh_path_bar(self):
        for child in self.path_bar.winfo_children():
            child.destroy()
        crumbs = breadcrumb_parts(self.config_data["buttons"], self.current_path)
        for position, (text, depth) in enumerate(crumbs):
            last = position == len(crumbs) - 1
            ctk.CTkButton(
                self.path_bar,
                text=text,
                height=26,
                width=10,
                corner_radius=6,
                fg_color=T("#2563EB") if last else "transparent",
                hover_color=T("#1D4ED8") if last else "#374151",
                text_color=T("#FFFFFF", "text") if last else "#9CA3AF",
                font=ctk.CTkFont(size=12, weight="bold" if last else "normal"),
                command=lambda d=depth: self.navigate(self.current_path[:d])
            ).pack(side="left", padx=(0, 2))
            if not last:
                ctk.CTkLabel(
                    self.path_bar, text="›", text_color=T("#6B7280", "text"), width=10
                ).pack(side="left", padx=2)

    # --------------------------------------------------------
    # GRID
    # --------------------------------------------------------

    def on_grid_resize(self, _event=None):
        if self._resize_job is not None:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(120, self._apply_grid_resize)

    def _apply_grid_resize(self):
        self._resize_job = None
        self.update_compact()
        width, height = self._grid_viewport_size()
        last = self._last_grid_size
        if last is None or abs(width - last[0]) > 2 or abs(height - last[1]) > 2:
            self.refresh_grid()

    def _grid_viewport_size(self):
        """Visible size of the button area, in CTk units (without Windows scaling)."""
        scaling = self._ui_scaling()
        canvas = getattr(self.grid_container, "_parent_canvas", None) or self.grid_container.master
        try:
            width, height = canvas.winfo_width(), canvas.winfo_height()
        except Exception:
            width = height = 1
        if width <= 60 or height <= 60:
            width = self.main_frame.winfo_width() - 90
            height = self.main_frame.winfo_height() - 150
        return width / scaling, height / scaling

    def refresh_grid(self):

        for widget in self.grid_container.winfo_children():
            widget.destroy()
        self.background.attach(self.grid_container)  # wallpaper under the buttons

        self.button_widgets.clear()
        self.slot_widgets.clear()
        self._volume_widgets = []  # knobs and sliders showing the system volume
        self.loaded_images.clear()

        rows = self.config_data.get("rows", DEFAULT_ROWS)
        columns = self.config_data.get("columns", DEFAULT_COLUMNS)
        buttons = self.current_buttons()
        in_folder = bool(self.current_path)
        self.refresh_path_bar()

        self.update_idletasks()
        viewport_width, viewport_height = self._grid_viewport_size()
        self._last_grid_size = (viewport_width, viewport_height)
        zoom = self.get_zoom()
        self.button_width, self.button_height = grid_button_size(
            viewport_width,
            viewport_height,
            rows,
            columns,
            zoom,
            self.compact,
            self.cell_gap,
            BUTTON_WIDTH,
            BUTTON_HEIGHT,
        )

        self.grid_container.grid_anchor("n")
        for row in range(rows):
            self.grid_container.grid_rowconfigure(row, weight=1 if zoom is None else 0)
        for col in range(columns):
            self.grid_container.grid_columnconfigure(col, weight=1 if zoom is None else 0)

        total_slots = rows * columns

        for index in range(total_slots):

            row, col = grid_cell(index, columns)

            if in_folder and index == 0:
                self.create_back_button(row, col)
                continue

            button_data = buttons.get(str(index))

            if button_data:
                self.create_configured_button(index, row, col, button_data)
            else:
                self.create_empty_slot(index, row, col)

        self.update_zoom_label()
        self.refresh_profile_menu()
        self.update_status()

    def create_empty_slot(self, index, row, col):

        compact = self.button_width < 150 or self.button_height < 90
        empty = ctk.CTkButton(
            self.grid_container,
            text="＋" if compact else "＋\n\nEmplacement vide",
            font=ctk.CTkFont(size=22 if compact else min(13, max(9, self.button_width // 10))),
            width=self.button_width,
            height=self.button_height,
            corner_radius=14,
            fg_color=T("#172033"),
            hover_color=("#CBD5E1", "#243149"),
            border_width=1,
            border_color=("#CBD5E1", "#263449"),
            text_color=T("#64748B", "text"),
            command=lambda i=index: self.add_button_at(i)
        )

        empty.grid(row=row, column=col, padx=self.cell_gap, pady=self.cell_gap, sticky="nsew")

        self.slot_widgets[index] = empty

    def create_back_button(self, row, col):
        names = folder_names(self.config_data["buttons"], self.current_path)
        parent_name = parent_folder_name(names)
        compact = self.button_width < 110 or self.button_height < 80
        back = ctk.CTkButton(
            self.grid_container,
            text="← Retour" if compact else f"←\nRetour\n({parent_name})",
            font=self._ctk_font(max(10, min(16, self.button_width // 9))),
            width=self.button_width,
            height=self.button_height,
            corner_radius=14,
            fg_color=T("#374151"),
            hover_color=T("#4B5563"),
            command=self.go_back
        )
        back.grid(row=row, column=col, padx=self.cell_gap, pady=self.cell_gap, sticky="nsew")
        back.bind("<Enter>", lambda _e, n=parent_name: self.show_tooltip(f"Retour vers : {n}"))
        back.bind("<Leave>", lambda _e: self.hide_tooltip())
        self.slot_widgets[0] = back

    def _folder_icon(self, width, height, color, count):
        """Drawn folder icon (tab + front face) with the number of items."""
        key = ("folder", width, height, color, count)
        cached = self._image_cache.get(key)
        if cached:
            return cached[1]
        scale = 4  # drawn larger then reduced: smooth edges
        big_w, big_h = width * scale, height * scale
        image = Image.new("RGBA", (big_w, big_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        back = blend_app_colors(color, "#FFFFFF", 0.45)
        front = blend_app_colors(color, "#FFFFFF", 0.80)
        radius = int(big_h * 0.12)
        draw.rounded_rectangle(
            (0, 0, int(big_w * 0.45), int(big_h * 0.5)), radius=radius, fill=back
        )
        draw.rounded_rectangle(
            (0, int(big_h * 0.16), big_w - 1, big_h - 1), radius=radius, fill=back
        )
        draw.rounded_rectangle(
            (0, int(big_h * 0.34), big_w - 1, big_h - 1), radius=radius, fill=front
        )
        if count:
            label = str(count if count < 100 else "99+")
            font = None
            for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
                try:
                    font = ImageFont.truetype(name, int(big_h * 0.36))
                    break
                except OSError:
                    continue
            if font is None:
                font = ImageFont.load_default()
            left, top, right, bottom = draw.textbbox((0, 0), label, font=font)
            draw.text(
                ((big_w - (right - left)) / 2 - left,
                 int(big_h * 0.34) + (big_h * 0.66 - (bottom - top)) / 2 - top),
                label, fill=blend_app_colors(color, "#000000", 0.25), font=font
            )
        icon = image.resize((width, height), Image.LANCZOS)
        self._image_cache[key] = (0, icon)
        return icon

    def _load_source_image(self, image_path):
        """Cached PIL image (reloaded if the file changes): fewer disk reads."""
        try:
            stamp = os.path.getmtime(image_path)
        except OSError:
            return None
        cached = self._image_cache.get(image_path)
        if cached and cached[0] == stamp:
            return cached[1]
        with Image.open(image_path) as source_image:
            loaded_image = source_image.copy()
        self._image_cache[image_path] = (stamp, loaded_image)
        return loaded_image

    def build_button_face(self, data, button_width, button_height):
        """(image, font size, text) of a button, never cutting a word."""
        folder_icon = None
        if is_folder(data):
            locked = is_locked(data)
            data = dict(data)
            data["name"] = ("🔒 " if locked else "") + (data.get("name") or "Dossier")
            data["hotkey"] = ""
            if locked:
                data["children"] = {}  # the content of a locked folder cannot be guessed
            if not (data.get("image") and os.path.exists(data.get("image", ""))):
                icon_height = max(24, min(60, int(button_height * 0.42)))
                icon_width = max(30, min(int(icon_height * 1.3), button_width - 20))
                children = data.get("children") or {}
                pil_icon = self._folder_icon(
                    icon_width, icon_height, data.get("color", "#B45309"), len(children)
                )
                folder_icon = ctk.CTkImage(
                    light_image=pil_icon, dark_image=pil_icon, size=(icon_width, icon_height)
                )
        if not is_folder(data) and has_live_tokens(data.get("name", "")):
            data = dict(data)
            data["name"] = expand_live(data["name"], variables=self.shared_variables)
        hotkey = self.pretty_hotkey(data.get("hotkey") or "")  # readable display (Ctrl+Maj+X)
        image_full = bool(data.get("image_full", False))
        image_path = data.get("image", "")
        image = folder_icon

        if image_path and os.path.exists(image_path) and folder_icon is None:
            try:
                loaded_image = self._load_source_image(image_path)
                if loaded_image is None:
                    raise OSError(image_path)
                if image_full:
                    box_width, box_height = button_width - 10, button_height - 10
                else:
                    icon = max(16, min(45, button_width - 16, int(button_height * 0.4)))
                    box_width = box_height = icon
                ratio = min(
                    box_width / loaded_image.width,
                    box_height / loaded_image.height
                )
                image = ctk.CTkImage(
                    light_image=loaded_image,
                    dark_image=loaded_image,
                    size=(
                        max(1, int(loaded_image.width * ratio)),
                        max(1, int(loaded_image.height * ratio))
                    )
                )
            except Exception:
                image = None

        if image is not None and image_full:
            return image, 12, ""

        image_height = 0 if image is None else image.cget("size")[1] + 6
        step_count = len(data.get("steps") or [])
        chain_badge = f"  ⛓ {step_count}" if step_count > 1 and not is_folder(data) else ""
        text_size, text = fit_text(
            data.get("name", "Bouton"),
            hotkey,
            button_width,
            button_height,
            data.get("text_size", 14),
            bool(data.get("text_auto", True)),
            self._font_for_size,
            image_height,
            bool(self.config_data.get("show_hotkeys_on_buttons", True))
        )
        if chain_badge:
            text = f"{text}\n⛓ {len(data.get('steps') or [])}"
        return image, text_size, text

    def make_level_setter(self, mode, name, kind="Curseur"):
        """apply(value 0-100) function: sets the volume or brightness in the background; if a call is
        in progress, only the latest value is kept. Shared by the slider and the knob."""
        state = {"busy": False, "pending": None}

        def apply(value):
            self._volume_set_at = time.monotonic()
            if state["busy"]:
                state["pending"] = value
                return
            state["busy"] = True

            def work(current):
                try:
                    while current is not None:
                        if mode == "volume":
                            change_system_volume("set", current)
                        else:
                            change_brightness("set", current)
                        current, state["pending"] = state["pending"], None
                except Exception as error:
                    message = str(error)
                    self.after(0, lambda: self.log_execution(f"{kind} « {name} » : {message}", "warning"))
                finally:
                    state["busy"] = False

            threading.Thread(target=work, args=(value,), daemon=True).start()

        return apply

    def create_slider_widget(self, index, row, col, data):
        """Programmable 0-100 % slider (volume or brightness), by finger or mouse."""
        color = data.get("color", "#2563EB")
        width = getattr(self, "button_width", BUTTON_WIDTH)
        height = getattr(self, "button_height", BUTTON_HEIGHT)
        mode = data.get("knob_mode", "volume")
        name = data.get("name", "Curseur")
        apply = self.make_level_setter(mode, name)
        state = {"last": 0.0}

        def on_change(value):
            now = time.monotonic()
            if now - state["last"] >= 0.08:  # do not saturate while dragging
                state["last"] = now
                apply(value)

        card = SliderCard(
            self.grid_container, width, height, color=color, name=name, mode=mode,
            text_color=data.get("text_color", "#FFFFFF"), on_change=on_change, on_release=apply,
            text_size=knob_logic.manual_text_size(data),
            on_move=lambda event, phase, i=index: self.drag_phase(event, phase, i)
        )
        card.grid(row=row, column=col, padx=self.cell_gap, pady=self.cell_gap, sticky="nsew")
        if mode == "volume":
            self._volume_widgets.append(card)

        def read_initial():  # actual position at display time
            try:
                from system_actions import get_system_volume_percent
                level = get_system_volume_percent() if mode == "volume" else None
            except Exception:
                level = None
            try:
                self.after(0, lambda: card.winfo_exists() and card.set_value(level))
            except Exception:
                pass

        threading.Thread(target=read_initial, daemon=True).start()
        for widget in (card, *card.winfo_children()):
            widget.bind("<Button-3>", lambda event, i=index: self.open_context_menu(event, i), add="+")
        self.button_widgets[index] = card
        self.slot_widgets[index] = card

    def create_knob_widget(self, index, row, col, data):
        """Knob: drawn dial that really turns (mouse wheel or circular drag)."""
        mode = data.get("knob_mode", "volume")
        # rounded plate (like the other buttons): the dial stays readable on any wallpaper
        plate = ctk.CTkFrame(self.grid_container, width=self.button_width, height=self.button_height,
                             corner_radius=16, fg_color=T("#111827"))
        plate.grid(row=row, column=col, padx=self.cell_gap, pady=self.cell_gap, sticky="nsew")
        plate.grid_propagate(False)
        plate.pack_propagate(False)
        size = max(60, min(self.button_width, self.button_height) - 10)
        try:
            step = knob_logic.parse_step(data.get("knob_step", ""), mode)
        except ValueError:
            step = knob_logic.KNOB_DEFAULT_STEP.get(mode, 1)
        active = self.active_toggle_key == (tuple(self.current_path), index)
        knob = KnobCanvas(
            plate, size, color=data.get("color", "#7C3AED"), name=data.get("name", "Molette"),
            mode=mode, step=step, bg=resolve_bg(plate), active=active,
            text_color=data.get("text_color", "#FFFFFF"),
            on_notch=lambda direction, i=index: self.turn_knob(i, None, direction),
            on_value=(self.make_level_setter(mode, data.get("name", "Molette"), "Molette")
                      if mode in MODE_VALUE else None),
            on_click=lambda i=index: self.handle_button_click(i),
            on_context=lambda event, i=index: self.open_context_menu(event, i),
            text_size=knob_logic.manual_text_size(data),
            on_move=lambda event, phase, i=index: self.drag_phase(event, phase, i)
        )
        knob.place(relx=0.5, rely=0.5, anchor="center")
        bind_move((plate,), lambda event, phase, i=index: self.drag_phase(event, phase, i))
        description = data.get("description", "")
        knob.bind("<Enter>", lambda _e, text=description: (knob._set_hover(True), self.show_tooltip(text)), add="+")
        knob.bind("<Leave>", lambda _e: self.hide_tooltip(), add="+")
        # Shift + drag anywhere = move the button (dragging on the dial turns it)
        knob.bind("<Shift-ButtonPress-1>", lambda event, i=index: self.start_drag(event, i))
        knob.bind("<Shift-B1-Motion>", self.update_drag)
        knob.bind("<Shift-ButtonRelease-1>", self.finish_drag)
        if mode == "volume":
            self._volume_widgets.append(knob)

            def read_initial():
                try:
                    from system_actions import get_system_volume_percent
                    level = get_system_volume_percent()
                    self.after(0, lambda: knob.winfo_exists() and knob.set_value(level))
                except Exception:
                    pass
            threading.Thread(target=read_initial, daemon=True).start()
        elif mode == "brightness":
            knob.set_value(50)
        self.button_widgets[index] = plate
        self.slot_widgets[index] = plate

    def create_configured_button(self, index, row, col, data):
        if data.get("slider") and not is_folder(data):
            self.create_slider_widget(index, row, col, data)
            return
        if data.get("knob") and not is_folder(data):
            self.create_knob_widget(index, row, col, data)
            return

        description = data.get("description", "")
        color = data.get("color", "#2563EB")
        text_color = data.get("text_color", "#FFFFFF")
        button_width = getattr(self, "button_width", BUTTON_WIDTH)
        button_height = getattr(self, "button_height", BUTTON_HEIGHT)
        is_knob = bool(data.get("knob")) and not is_folder(data)
        if is_knob:  # knob: a circle, as large as the shortest side
            button_width = button_height = min(button_width, button_height)

        image, text_size, display_text = self.build_button_face(
            data, button_width, button_height
        )
        if image is not None:
            self.loaded_images[index] = image

        # A plate has the same colour as the button so that the rounded corners
        # do not reveal the grid (or the background) underneath.
        corner_radius = button_width // 2 if is_knob else 6 if is_folder(data) else 14
        plate = ctk.CTkFrame(
            self.grid_container, width=button_width, height=button_height,
            corner_radius=corner_radius, fg_color=color
        )
        plate.grid(row=row, column=col, padx=self.cell_gap, pady=self.cell_gap, sticky="" if is_knob else "nsew")

        button = ctk.CTkButton(
            self.grid_container,
            text=display_text,
            image=image,
            compound="top",
            font=self._ctk_font(text_size),
            width=button_width,
            height=button_height,
            corner_radius=corner_radius,
            fg_color=color,
            hover_color=adjust_hover_color(color),
            text_color=text_color,
            border_width=(
                4 if is_folder(data)
                else 3 if self.active_toggle_key == (tuple(self.current_path), index)
                else 5 if is_knob else 0
            ),
            border_color=(
                blend_app_colors(color, "#FFFFFF", 0.6) if is_folder(data) or (
                    is_knob and self.active_toggle_key != (tuple(self.current_path), index)
                ) else "#FBBF24"
            ),
            command=lambda i=index: self.handle_button_click(i)
        )

        button.grid(row=row, column=col, padx=self.cell_gap, pady=self.cell_gap, sticky="" if is_knob else "nsew")
        if is_knob:
            shrink_round_padding(button)
            button.bind("<MouseWheel>", lambda event, i=index: self.turn_knob(i, event))  # Windows
            button.bind("<Button-4>", lambda event, i=index: self.turn_knob(i, event, 1))  # Linux/X11
            button.bind("<Button-5>", lambda event, i=index: self.turn_knob(i, event, -1))

        # Simple tooltip through events
        button.bind("<Enter>", lambda event, text=description: self.show_tooltip(text))
        button.bind("<Leave>", lambda event: self.hide_tooltip())

        # Right click = menu
        button.bind("<Button-3>", lambda event, i=index: self.open_context_menu(event, i))

        button.bind("<ButtonPress-1>", lambda event, i=index: self.start_drag(event, i))
        button.bind("<B1-Motion>", self.update_drag)
        button.bind("<ButtonRelease-1>", self.finish_drag)

        self.button_widgets[index] = button
        self.slot_widgets[index] = button

    def capture_hotkey_dialog(self, parent, on_result):
        """Reliable capture of a combination through the "keyboard" library (like the shortcuts
        themselves): Ctrl, Alt, Shift, Win and any key."""
        window = ctk.CTkToplevel(parent)
        window.title("Capture clavier")
        window.geometry("400x250")
        window.resizable(False, False)
        window.transient(parent)
        try:
            window.grab_set()
        except tk.TclError:
            pass

        ctk.CTkLabel(
            window,
            text="Appuie sur la combinaison souhaitée",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=(26, 4))
        ctk.CTkLabel(
            window,
            text="Maintiens les touches (ex : Ctrl + S) puis relâche pour valider.",
            text_color=T("#9CA3AF", "text"),
            font=ctk.CTkFont(size=11)
        ).pack()
        preview = ctk.CTkLabel(
            window,
            text="En attente…",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=T("#60A5FA", "text")
        )
        preview.pack(pady=22)

        state = {"names": [], "done": False, "hook": None}

        # Existing shortcuts must not fire during the capture
        self.unregister_all_hotkeys()

        def pretty(names):
            try:
                return global_keyboard.get_hotkey_name(names)
            except Exception:
                return "+".join(names)

        def close():
            state["done"] = True
            hook, state["hook"] = state["hook"], None
            if hook is not None:
                try:
                    global_keyboard.unhook(hook)
                except Exception:
                    pass
            self.register_all_hotkeys()
            if window.winfo_exists():
                window.destroy()

        def finish():
            result = pretty(state["names"])
            close()
            if result:
                on_result(result)

        def safe_after(callback):
            try:
                window.after(0, callback)
            except Exception:
                pass

        def update_preview():
            if window.winfo_exists() and not state["done"]:
                preview.configure(text=pretty(state["names"]))

        def on_event(event):
            if state["done"] or not event.name:
                return
            if event.event_type == "down":
                if event.name not in state["names"]:
                    state["names"].append(event.name)
                safe_after(update_preview)
            elif state["names"]:
                # First release with at least one key held: validate
                state["done"] = True
                safe_after(finish)

        state["hook"] = global_keyboard.hook(on_event)
        window.protocol("WM_DELETE_WINDOW", close)
        ctk.CTkButton(
            window,
            text="Annuler",
            fg_color=T("#374151"),
            hover_color=T("#4B5563"),
            command=close
        ).pack(pady=(0, 16))
        window.focus_force()

    def keyboard_layout(self):
        """'fr' for an AZERTY keyboard, 'us' otherwise (detected once)."""
        if getattr(self, "_keyboard_layout", None) is None:
            try:
                self._keyboard_layout = hotkeys.detect_layout(
                    ctypes.windll.user32.GetKeyboardLayout(0)
                )
            except Exception:
                self._keyboard_layout = "fr"
        return self._keyboard_layout

    def normalize_saved_hotkey(self, hotkey):
        """Canonical form: key order and Shift variants do not matter."""
        return hotkeys.canonical(hotkey, self.keyboard_layout())

    def pretty_hotkey(self, hotkey):
        return hotkeys.pretty(hotkey, getattr(self, "language", "fr"), self.keyboard_layout())

    def _hotkey_fire(self, index, path):
        """Launch by shortcut, without double triggering (with / without Shift variants)."""
        key = (tuple(path), index)
        now = time.monotonic()
        if now - self._hotkey_last.get(key, 0.0) < 0.3:
            return
        self._hotkey_last[key] = now
        self.after(0, self.execute_button, index, path)

    def handle_button_click(self, index):
        if self.suppress_next_click:
            self.suppress_next_click = False
            return

        if is_folder(self.current_buttons().get(str(index))):
            self.open_folder_at(index)
            return
        self.execute_button(index)

    def turn_knob(self, index, event, direction=None):
        """One wheel notch on a round button: volume, brightness, track or profile."""
        data = self.current_buttons().get(str(index)) or {}
        if not data.get("knob"):
            return
        if direction is None:
            direction = 1 if event.delta > 0 else -1
        mode = data.get("knob_mode", "volume")
        now = time.monotonic()
        last = getattr(self, "_knob_last", {})
        if now - last.get(index, 0.0) < knob_logic.KNOB_MIN_DELAY.get(mode, 0.0):
            return "break"
        self._knob_last = {**last, index: now}
        try:
            step = knob_logic.parse_step(data.get("knob_step", ""), mode)
        except ValueError as error:
            self.log_execution(f"Molette « {data.get('name', '')} » : {error}", "warning")
            return "break"
        name = data.get("name", "Molette")
        label = "+" if direction > 0 else "−"

        if mode == "profile":
            names = list(self.config_data.get("profiles", {}))
            target = knob_logic.next_profile(names, self.config_data.get("active_profile"), direction)
            if target:
                self.switch_profile(target)
                self.refresh_profile_menu()
            return "break"

        def work():
            try:
                if mode == "volume":
                    result = change_system_volume("up" if direction > 0 else "down", step)
                elif mode == "brightness":
                    result = change_brightness("up" if direction > 0 else "down", step)
                else:
                    result = send_media_key("next track" if direction > 0 else "previous track")
                self.after(0, lambda: self.status_label.configure(
                    text=f"● {name} {label} : {result}", text_color=T("#4ADE80", "text")))
            except Exception as error:
                message = str(error)
                self.after(0, lambda: self.log_execution(f"Molette « {name} » : {message}", "warning"))

        threading.Thread(target=work, daemon=True).start()
        return "break"

    def drag_phase(self, event, phase, index):
        """Move from a slider or a knob (same principle as the buttons)."""
        if phase == "press":
            self.start_drag(event, index)
        elif phase == "motion":
            self.update_drag(event)
        else:
            self.finish_drag(event)

    def start_drag(self, event, index):
        self.drag_index = index
        self.drag_moved = False
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root

    def update_drag(self, event):
        if self.drag_index is None:
            return

        if (
            abs(event.x_root - self.drag_start_x) > 8
            or abs(event.y_root - self.drag_start_y) > 8
        ):
            self.drag_moved = True
            self.status_label.configure(
                text="● Dépose le bouton sur un emplacement",
                text_color=T("#60A5FA", "text")
            )

    def finish_drag(self, event):
        if self.drag_index is None:
            return

        source_index = self.drag_index
        moved = self.drag_moved
        self.drag_index = None
        self.suppress_next_click = moved
        if moved:
            # If the release happens outside the button, no click is emitted:
            # reset the flag so the next real click is not swallowed.
            self.after(150, lambda: setattr(self, "suppress_next_click", False))

        if not moved:
            return

        target_widget = self.winfo_containing(event.x_root, event.y_root)
        target_index = None
        while target_widget is not None:
            for index, widget in self.slot_widgets.items():
                if widget == target_widget:
                    target_index = index
                    break
            if target_index is not None or target_widget == self.grid_container:
                break
            target_widget = target_widget.master

        buttons = self.current_buttons()
        if target_index is not None and target_index != source_index:
            if self.current_path and target_index == 0:
                self.move_to_parent(source_index)  # dropped on "Back"
            elif is_folder(buttons.get(str(target_index))):
                self.move_into_folder(source_index, target_index)
            else:
                self.move_button(source_index, target_index)
        else:
            self.update_status()

    def _after_structure_change(self, message):
        self.commit()
        self.unregister_all_hotkeys()
        self.refresh_grid()
        self.register_all_hotkeys()
        self.status_label.configure(text=f"● {message}", text_color=T("#4ADE80", "text"))

    def move_into_folder(self, source_index, folder_index):
        buttons = self.current_buttons()
        data = buttons.get(str(source_index))
        folder = buttons.get(str(folder_index))
        if not data or not is_folder(folder) or source_index == folder_index:
            return
        if len(self.current_path) + 1 + depth_of_subtree(data) > MAX_DEPTH:
            messagebox.showinfo(
                "Dossiers trop imbriqués",
                f"Les dossiers ne peuvent pas dépasser {MAX_DEPTH} niveaux."
            )
            return
        children = folder.setdefault("children", {})
        slot = free_slot(children, self.total_slots(), self.current_path + [str(folder_index)])
        if slot is None:
            messagebox.showinfo(
                "Dossier plein",
                f"Le dossier « {folder.get('name', 'Dossier')} » n'a plus d'emplacement libre."
            )
            return
        children[str(slot)] = buttons.pop(str(source_index))
        self._after_structure_change(
            f"« {data.get('name', 'Bouton')} » rangé dans « {folder.get('name', 'Dossier')} »"
        )

    def move_to_parent(self, source_index):
        if not self.current_path:
            return
        parent_path = self.current_path[:-1]
        parent = self.buttons_at(parent_path)
        buttons = self.current_buttons()
        data = buttons.get(str(source_index))
        if parent is None or not data:
            return
        slot = free_slot(parent, self.total_slots(), parent_path)
        if slot is None:
            messagebox.showinfo(
                "Dossier plein", "Le dossier parent n'a plus d'emplacement libre."
            )
            return
        parent[str(slot)] = buttons.pop(str(source_index))
        self._after_structure_change(
            f"« {data.get('name', 'Bouton')} » déplacé vers le dossier parent"
        )

    def move_button(self, source_index, target_index):
        buttons = self.current_buttons()
        if self.current_path and 0 in (source_index, target_index):
            return  # slot 0 of a folder is the "Back" button
        source_key = str(source_index)
        target_key = str(target_index)
        source_data = buttons.get(source_key)

        if not source_data:
            return

        if target_key in buttons:
            choice = messagebox.askyesnocancel(
                "Emplacement occupé",
                "Oui : remplacer le bouton existant.\n"
                "Non : pousser les boutons entre les deux emplacements."
            )
            if choice is None:
                return

            if choice:
                buttons[target_key] = source_data
                del buttons[source_key]
            else:
                # Each button between the two slots moves back one step towards
                # the source; a possible gap simply absorbs the shift.
                del buttons[source_key]
                if target_index > source_index:
                    for index in range(source_index + 1, target_index + 1):
                        if str(index) in buttons:
                            buttons[str(index - 1)] = buttons.pop(str(index))
                else:
                    for index in range(source_index - 1, target_index - 1, -1):
                        if str(index) in buttons:
                            buttons[str(index + 1)] = buttons.pop(str(index))
                buttons[target_key] = source_data
        else:
            buttons[target_key] = source_data
            del buttons[source_key]

        self.commit()
        self.unregister_all_hotkeys()
        self.refresh_grid()
        self.register_all_hotkeys()
        self.status_label.configure(
            text="● Bouton déplacé",
            text_color=T("#4ADE80", "text")
        )

    # --------------------------------------------------------
    # EXECUTION
    # --------------------------------------------------------

    def log_execution(self, message, level="info"):
        self.execution_log = append_execution_entry(
            self.execution_log,
            message,
            level,
            time.strftime("%H:%M:%S"),
            time.strftime("%Y-%m-%d %H:%M:%S"),
        )

    def open_execution_log(self):
        open_execution_log_window(self)

    def execute_action_step(self, step):
        if self.stop_event.is_set():
            raise InterruptedError("Macro arrêtée par l'utilisateur")
        step = upgrade_action(dict(step))  # old merged actions

        action_type = step.get("action_type", "program")
        action = str(step.get("action", "")).strip()

        # A click on the button gave focus to this application: give it
        # back to the previous window before targeting keyboard / active window.
        if action_type in {"hotkey", "text", "active_window"}:
            activate_previous_window()

        if action_type == "open_url":
            return open_url(self._tokens(action, url_encode=True))
        if action_type == "build_exe":
            return open_builder(action)
        if action_type == "program":
            legacy_extension = (
                step.get("custom_extension") if step.get("extension") == "Autre"
                else step.get("extension", "Auto")
            )
            return launch_program(
                action,
                step.get("mode") if step.get("mode") in ("exact", "contains") else "exact",
                legacy_extension or "Auto",
                step.get("fallback", ""),
                step.get("arguments", ""),
                step.get("workdir", ""),
                bool(step.get("admin", False))
            )
        if action_type == "powershell_command":
            timeout = float(str(step.get("timeout", 30)).replace(",", "."))
            return run_command(
                action, step.get("mode") == "wait", timeout, self.stop_event
            )
        if action_type == "hotkey":
            return send_hotkey(action)
        if action_type == "text":
            return type_text(self._tokens(action), step.get("key_delay", ""), self.stop_event)
        if action_type == "copy_text":
            if not action:
                return clear_clipboard()
            return set_clipboard_text(self._tokens(action))
        if action_type == "wait":
            # "2", "500 ms", "1 min", "2-5" or "1 s - 3 s" (random)
            low, high = parse_random_range(action)
            if low == high:
                if self.stop_event.wait(low):
                    raise InterruptedError("Macro arrêtée par l'utilisateur")
                return f"Attente de {low:g} seconde(s) terminée"
            return wait_random(action, self.stop_event)
        if action_type in DETECTION_ACTIONS:
            timeout = float(str(step.get("timeout", 30)).replace(",", "."))
            if timeout < 1 or timeout > 300:
                raise ValueError("Le timeout doit être compris entre 1 et 300 secondes.")
            return run_detection_step(DETECTION_ACTIONS[action_type], step, timeout, self.stop_event)
        if action_type == "wait_screen_change":
            timeout = float(str(step.get("timeout", 30)).replace(",", "."))
            if timeout < 1 or timeout > 300:
                raise ValueError("Le timeout doit être compris entre 1 et 300 secondes.")
            return wait_screen_change(step, timeout, self.stop_event)
        if action_type == "wait_screen_stable":
            timeout = float(str(step.get("timeout", 30)).replace(",", "."))
            if timeout < 1 or timeout > 300:
                raise ValueError("Le timeout doit être compris entre 1 et 300 secondes.")
            return wait_screen_stable(step, timeout, self.stop_event)
        if action_type == "wait_file":
            timeout = float(str(step.get("timeout", 30)).replace(",", "."))
            if timeout < 1 or timeout > 300:
                raise ValueError("Le timeout doit être compris entre 1 et 300 secondes.")
            return wait_file(action, step.get("mode", "appear") == "appear", timeout, self.stop_event)
        if action_type == "wait_sound_file":
            import sound_match

            timeout = float(str(step.get("timeout", 30)).replace(",", "."))
            if timeout < 1 or timeout > 300:
                raise ValueError("Le timeout doit être compris entre 1 et 300 secondes.")
            return sound_match.wait_for_sound(
                action, sound_match.parse_similarity(step.get("similarity")), timeout, self.stop_event
            )
        if action_type == "text_variable":
            return apply_text_variable(step, self.current_state or MacroState())
        if action_type == "notify":
            return notify(self._tokens(action), self._tokens(step.get("title") or "StreamDeck Emkytods"))
        if action_type == "speak":
            return speak(self._tokens(action), step.get("mode") == "wait", self.stop_event)
        if action_type == "close_window":
            return close_window(action)
        if action_type == "show_desktop":
            return show_desktop()
        if action_type == "clipboard_transform":
            return clipboard_transform(step.get("mode", "plain"))
        if action_type == "file_operation":
            return file_operation(step.get("mode", "copy"), action, step.get("destination", ""))
        if action_type == "wait_until":
            return wait_until(action, self.stop_event)
        if action_type == "focus_window":
            return focus_window(action)
        if action_type == "dark_mode":
            return set_dark_mode(step.get("mode", "toggle"))
        if action_type == "empty_recycle_bin":
            return empty_recycle_bin()
        if action_type == "screen_off":
            return screen_off()
        if action_type == "play_sound":
            return play_sound(action)
        if action_type == "bluetooth":
            return toggle_bluetooth(step.get("mode", "toggle"))
        if action_type == "media":
            return send_media_key({
                "play_pause": "play/pause media", "previous": "previous track"
            }.get(step.get("mode"), "next track"))
        if action_type == "active_window":
            window_mode = step.get("mode", "minimize")
            if window_mode == "next_screen":
                return move_foreground_window_to_next_screen()
            if window_mode.startswith("snap_"):
                return snap_window(window_mode[5:])
            return control_active_window(window_mode)
        if action_type == "microphone":
            return toggle_microphones(step.get("mode", "toggle"))
        if action_type == "system_volume" and str(step.get("mode", "up")).startswith("mute_"):
            return toggle_system_mute({
                "mute_toggle": "toggle", "mute_on": "disable", "mute_off": "enable"
            }[step["mode"]])
        if action_type == "system_volume":
            amount = float(str(action or "5").replace(",", "."))
            minimum = 0 if step.get("mode", "up") == "set" else 1
            if amount < minimum or amount > 100:
                raise ValueError(
                    f"Le volume doit être compris entre {minimum} et 100 %."
                )
            return change_system_volume(step.get("mode", "up"), amount)
        if action_type == "lock_windows":
            return lock_windows()
        if action_type == "open_location":
            location_mode = step.get("mode", "folder")
            if location_mode == "documents":
                return open_windows_folder("Documents")
            if location_mode == "downloads":
                return open_windows_folder("Downloads")
            if location_mode == "recycle_bin":
                return open_recycle_bin()
            return open_folder(action)
        if action_type == "screenshot":
            return save_screenshot(
                action,
                step.get("mode", "full"),
                step.get("screen_target", "all"),
                step.get("region", "")
            )
        if action_type == "windows_tool":
            return open_windows_tool(step.get("mode", "task_manager"))
        if action_type == "screen_record":
            self._set_macro_status(
                "● Enregistrement vidéo : réappuie sur le bouton (ou le raccourci d'arrêt) pour arrêter",
                "#F87171"
            )
            return record_screen(
                action,
                step.get("mode", "full"),
                step.get("screen_target", "all"),
                step.get("region", ""),
                parse_video_duration(step.get("duration")),
                self.stop_event
            )
        if action_type == "clean_temp":
            return clean_temp(step.get("mode", "user"))
        if action_type == "defender":
            return windows_defender(step.get("mode", "quick"))
        if action_type == "system_info":
            return system_info(step.get("mode", "show"))
        if action_type == "network":
            return network_action(step.get("mode", "flush_dns"))
        if action_type in ("mouse_hold", "auto_click"):
            timing = parse_click_timing(action_type, step)
            self._set_macro_status(
                "● Actif : réappuie sur le bouton (ou le raccourci d'arrêt) pour arrêter",
                "#FBBF24"
            )
            mode = step.get("mode", "left")
            if action_type == "mouse_hold":
                result = hold_mouse_button(mode, timing, self.stop_event)
            else:
                result = auto_click(mode, timing, self.stop_event)
            if self.stop_event.is_set():
                raise InterruptedError("Macro arrêtée par l'utilisateur")
            return result
        if action_type in CONTROL_TYPES:
            raise RuntimeError(
                "Les étapes de flux (boucle, variable, condition) ne s'exécutent "
                "que dans la séquence complète : lance le bouton pour les tester."
            )
        if action_type in {"mouse_move", "mouse_move_game"}:
            distance, angle, duration = parse_mouse_move(step)
            return move_mouse(
                distance,
                angle,
                duration,
                self.stop_event,
                relative=action_type == "mouse_move_game"
            )
        if action_type == "kill_process":
            return kill_process(action)
        if action_type == "mouse_click":
            return mouse_click(action, step.get("mode", "left"))
        if action_type == "mouse_goto":
            x_value, y_value = parse_point(action)
            raw_duration = str(step.get("move_duration") or "").strip()
            duration = parse_duration(raw_duration, "ms", "La durée") if raw_duration else 0.0
            return move_mouse_to(x_value, y_value, duration, self.stop_event)
        if action_type == "mouse_goto_window":
            raw_duration = str(step.get("move_duration") or "").strip()
            duration = parse_duration(raw_duration, "ms", "La durée") if raw_duration else 0.0
            return move_mouse_to_window(action, duration, self.stop_event)
        if action_type == "comment":
            return "Repère : " + action
        if action_type == "wait_frames":
            return wait_frames(action, self.stop_event)
        if action_type == "key_hold":
            return key_hold(action, self.stop_event)
        if action_type == "key_repeat":
            return key_repeat(action, self.stop_event)
        if action_type == "virtual_desktop":
            return virtual_desktop(step.get("mode", "next"))
        if action_type in ("key_down", "key_up"):
            return key_event(action, action_type == "key_down")
        if action_type in ("mouse_down", "mouse_up"):
            return mouse_button_event(step.get("mode", "left"), action_type == "mouse_down")
        if action_type == "mouse_drag":
            parse_drag(action)
            raw_duration = str(step.get("move_duration") or "").strip()
            duration = parse_duration(raw_duration, "ms", "La durée") if raw_duration else 0.0
            return mouse_drag(action, step.get("mode", "left"), duration, self.stop_event)
        if action_type == "mouse_scroll":
            return scroll_mouse(action, step.get("mode", "down"), self.stop_event)
        if action_type == "message":
            return show_message(self._tokens(action))
        if action_type == "power":
            try:
                return power_action(step.get("mode", "sleep"))
            except InterruptedError:
                self.stop_event.set()  # cancel = clean stop, without an error window
                raise
        raise ValueError(f"Type d'action inconnu : {action_type}")

    def test_action_step(self, step, step_number):
        validation_error = self.validate_action_step(step, check_network=True)
        if validation_error:
            messagebox.showerror(
                "Étape invalide",
                f"Étape {step_number} : {validation_error}."
            )
            return
        if step.get("action_type") == "screen_record" and parse_video_duration(step.get("duration")) is None:
            messagebox.showerror(
                "Étape invalide",
                f"Étape {step_number} : indique une durée pour tester l'enregistrement "
                "(sans durée, il ne s'arrête qu'au second appui du bouton)."
            )
            return

        threading.Thread(
            target=self._test_action_step,
            args=(dict(step), step_number),
            daemon=True
        ).start()

    def _test_action_step(self, step, step_number):
        try:
            result = self.execute_action_step(step)
            self.after(
                0,
                lambda: self.status_label.configure(
                    text=f"● Test étape {step_number} : {result}",
                    text_color=T("#4ADE80", "text")
                )
            )
            self.log_execution(f"Test réussi de l'étape {step_number} : {result}")
        except Exception as error:
            self.after(
                0,
                lambda: self.status_label.configure(
                    text=f"● Test étape {step_number} échoué",
                    text_color=T("#F87171", "text")
                )
            )
            message = str(error)  # `error` no longer exists when the lambda runs
            self.log_execution(
                f"Test échoué de l'étape {step_number} : {message}",
                "error"
            )
            self.after(0, lambda: messagebox.showerror("Test de l'étape", message))

    def validate_action_step(self, step, check_network=False, step_count=None):
        step = upgrade_action(dict(step))  # old merged actions
        action_type = step.get("action_type", "program")
        action = os.path.expandvars(os.path.expanduser(str(step.get("action", "")).strip()))
        needs_value = action_needs_value(action_type, step.get("mode"))

        if needs_value and not action and not action_value_optional(action_type):
            return "aucune valeur n'est renseignée"

        if action_type == "open_url":
            parsed_url = urlparse(action)
            if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
                return "l'URL doit être complète, par exemple https://exemple.com"
            # Network check only during a test: at run time it
            # blocked the button when offline or if the site refuses automated
            # requests (HTTP 403 although it opens fine in a browser).
            if check_network:
                try:
                    request = Request(action, headers={"User-Agent": "StreamDeck Emkytods/1.0"})
                    with urlopen(request, timeout=5) as response:
                        if response.status >= 400:
                            return f"le site répond avec le code HTTP {response.status}"
                except HTTPError as error:
                    if error.code not in {401, 403, 405, 429}:
                        return f"le site répond avec le code HTTP {error.code}"
                except (URLError, TimeoutError, OSError) as error:
                    return f"le lien ne répond pas ({error})"

        elif action_type == "powershell_command":
            if not action:
                return "la commande est vide"
            try:
                if float(str(step.get("timeout", 30)).replace(",", ".")) < 1:
                    return "le timeout doit être d'au moins 1 seconde"
            except ValueError:
                return "le timeout doit être un nombre"

        elif action_type == "focus_window":
            if not action:
                return "le titre de la fenêtre est vide"

        elif action_type == "close_window":
            if not action:
                return "le titre de la fenêtre est vide"

        elif action_type == "text_variable":
            return validate_text_variable(step)

        elif action_type in ("notify", "speak"):
            if not action:
                return "le message est vide" if action_type == "notify" else "le texte à lire est vide"

        elif action_type == "file_operation":
            if not os.path.exists(action):
                return f"source introuvable : {action}"
            if not str(step.get("destination", "")).strip():
                return "la destination est vide"

        elif action_type == "wait_until":
            try:
                detection.parse_clock(action)
            except ValueError as error:
                return str(error)

        elif action_type == "play_sound":
            if action and not action.lower().endswith(".wav"):
                return "seuls les fichiers .wav sont pris en charge"
            if action and not os.path.isfile(action):
                return f"fichier son introuvable : {action}"

        elif action_type == "wait_sound_file":
            import sound_match

            if not os.path.isfile(action):
                return f"fichier son introuvable : {action}"
            try:
                sound_match.parse_similarity(step.get("similarity"))
                sound_match.SoundMatcher.from_file(action)
            except ValueError as error:
                return str(error)

        elif action_type == "open_location" and step.get("mode", "folder") == "folder":
            if not os.path.isdir(action):
                return f"dossier introuvable : {action}"

        elif action_type in ("screenshot", "screen_record"):
            if action_type == "screen_record":
                try:
                    parse_video_duration(step.get("duration"))
                except ValueError as error:
                    return str(error)
            screenshot_path = action
            parent_directory = (
                "" if os.path.isdir(screenshot_path) else os.path.dirname(screenshot_path)
            )
            if parent_directory and not os.path.isdir(parent_directory):
                return f"dossier de capture introuvable : {parent_directory}"
            if step.get("mode", "full") == "region":
                try:
                    coordinates = [
                        int(value.strip())
                        for value in str(step.get("region", "")).split(",")
                    ]
                    if (
                        len(coordinates) != 4
                        or coordinates[2] <= 0
                        or coordinates[3] <= 0
                    ):
                        raise ValueError
                except ValueError:
                    return "la zone doit respecter le format x,y,largeur,hauteur"

        elif action_type == "system_volume" and str(step.get("mode", "up")).startswith("mute_"):
            pass  # mute: no value to check

        elif action_type == "system_volume":
            try:
                amount = float(action.replace(",", "."))
                minimum = 0 if step.get("mode", "up") == "set" else 1
                if amount < minimum or amount > 100:
                    return f"le volume doit être compris entre {minimum} et 100 %"
            except ValueError:
                return "le volume doit être un nombre entre 1 et 100"

        elif action_type == "program":
            legacy_extension = (
                step.get("custom_extension") if step.get("extension") == "Autre"
                else step.get("extension", "Auto")
            )
            problem = check_program(
                str(step.get("action", "")),
                str(step.get("fallback", "")),
                step.get("mode") if step.get("mode") in ("exact", "contains") else "exact",
                legacy_extension or "Auto"
            )
            if problem:
                return problem
            workdir = os.path.expandvars(os.path.expanduser(str(step.get("workdir", "")).strip()))
            if workdir and not os.path.isdir(workdir):
                return f"dossier de travail introuvable : {workdir}"

        elif action_type in CONTROL_TYPES:
            return validate_control_step(step, step_count)

        elif action_type in {"mouse_move", "mouse_move_game"}:
            try:
                parse_mouse_move(step)
            except ValueError as error:
                return str(error)

        elif action_type in ("mouse_hold", "auto_click"):
            try:
                parse_click_timing(action_type, step)
            except ValueError as error:
                return str(error)

        elif action_type == "mouse_click":
            if action:
                try:
                    parse_point(action)
                except ValueError as error:
                    return str(error)

        elif action_type == "mouse_goto":
            try:
                parse_point(action)
                raw_duration = str(step.get("move_duration") or "").strip()
                if raw_duration and parse_duration(raw_duration, "ms", "La durée") > 10:
                    return "la durée du glissement ne peut pas dépasser 10 s"
            except ValueError as error:
                return str(error)

        elif action_type in ("key_down", "key_up"):
            if not action.strip():
                return "indique la touche (ex : a, shift, f5)"

        elif action_type in ("wait_frames", "key_hold", "key_repeat"):
            try:
                {"wait_frames": parse_frames, "key_hold": parse_key_hold,
                 "key_repeat": parse_key_repeat}[action_type](action)
            except ValueError as error:
                return str(error)

        elif action_type == "mouse_drag":
            try:
                parse_drag(action)
                raw_duration = str(step.get("move_duration") or "").strip()
                if raw_duration and parse_duration(raw_duration, "ms", "La durée") > 10:
                    return "la durée du glissement ne peut pas dépasser 10 s"
            except ValueError as error:
                return str(error)

        elif action_type == "mouse_scroll":
            try:
                parse_scroll(action)
            except ValueError as error:
                return str(error)

        elif action_type == "wait":
            try:
                parse_random_range(action)
            except ValueError as error:
                return str(error)

        elif action_type == "text":
            try:
                parse_key_delay(step.get("key_delay", ""))
            except ValueError as error:
                return str(error)

        elif action_type in DETECTION_ACTIONS:
            problem = detection.validate_detection(step, DETECTION_ACTIONS[action_type])
            if problem:
                return problem
            try:
                timeout = float(str(step.get("timeout", 30)).replace(",", "."))
                if timeout < 1 or timeout > 300:
                    return "le timeout doit être compris entre 1 et 300 secondes"
            except ValueError:
                return "le timeout doit être un nombre"

        elif action_type == "hotkey":
            if not action:
                return "raccourci vide"

        return None

    def _apply_active_highlight(self):
        for button_index, widget in self.button_widgets.items():
            active = self.active_toggle_key == (tuple(self.current_path), button_index)
            try:
                widget.configure(
                    border_width=3 if active else 0,
                    border_color=T("#FBBF24")
                )
            except Exception:
                pass

    def _clear_active_toggle(self):
        self.active_toggle_key = None
        self._apply_active_highlight()

    def execute_button(self, index, path=None):
        """Runs button `index` of folder `path` (default: the displayed folder)."""
        path = tuple(self.current_path if path is None else path)
        key = (path, index)
        data = self.button_at(path, index)
        if not data or is_folder(data):
            return
        active_running = bool(
            self.active_macro_thread and self.active_macro_thread.is_alive()
        )
        action = running_macro_action(active_running, self.active_toggle_key, key)
        if action != "start":
            if action == "stop_toggle":
                self.stop_macro()  # second press on a toggle button = disable
            else:
                self._set_macro_status("● Une macro est déjà en cours", "#FBBF24")
            return

        self.stop_event.clear()
        data = self.button_at(path, index) or {}
        self.active_toggle_key = key if is_toggle_macro(data) else None
        self._apply_active_highlight()
        self.after(0, lambda: self.set_stop_state("normal"))
        self.active_macro_thread = threading.Thread(
            target=self._execute_button,
            args=(index, path),
            daemon=True
        )
        self.active_macro_thread.start()

    def stop_macro(self):
        if self.active_macro_thread and self.active_macro_thread.is_alive():
            self.stop_event.set()
            self.set_stop_state("disabled")
            self.status_label.configure(
                text="● Arrêt de la macro demandé...",
                text_color=T("#FBBF24", "text")
            )

    def _set_macro_status(self, text, color):
        self.after(0, lambda: self.status_label.configure(
            text=text,
            text_color=color
        ))

    def _show_macro_error(self, title, message):
        self.after(0, lambda: messagebox.showerror(title, message))

    def _step_delay(self, step, key, label):
        """Delay of a step in seconds (accepts "0.5", "500 ms", "2 min")."""
        return step_delay(step, key, label)

    def _delay_error(self, step):
        return delay_error(step)

    def _execute_button(self, index, path=()):

        data = self.button_at(path, index)
        key = (tuple(path), index)

        if not data or is_folder(data):
            return

        button_name = data.get("name", "Bouton")
        self.log_execution(f"Début de la macro « {button_name} »")

        steps = data.get("steps")
        if not steps:
            default_mode = next(iter(
                action_definition(data.get("action_type", "program")).get(
                    "mode_labels", {"toggle": "Basculer"}
                )
            ))
            steps = [{
                "action_type": data.get("action_type", "program"),
                "action": data.get("action", ""),
                "mode": data.get("mode", default_mode),
                "continue_on_error": False
            }]

        step_count = len(steps)
        structure_errors = block_errors(steps)
        for step_index, step in enumerate(steps, start=1):
            validation_error = (
                structure_errors.get(step_index)
                or self.validate_action_step(step, step_count=step_count)
                or self._delay_error(step)
            )
            if validation_error:
                if step.get("continue_on_error", False) and step_index > 1:
                    self.log_execution(
                        f"Étape {step_index} ignorée : {validation_error}",
                        "warning"
                    )
                    continue
                self.log_execution(
                    f"Échec de validation à l'étape {step_index} : {validation_error}",
                    "error"
                )
                self._show_macro_error(
                    "Paramètre invalide",
                    f"Étape {step_index} ({action_label(step.get('action_type', 'program'))}) :\n"
                    f"{validation_error}.\n\nAucune étape n'a été exécutée."
                )
                self._set_macro_status(
                    f"● Paramètre invalide à l'étape {step_index}",
                    "#F87171"
                )
                return

        try:
            result_message = f"Exécuté : {data.get('name', 'Bouton')}"
            ignored_errors = []
            state = MacroState(shared=self.shared_variables)  # variables, loops and stopwatch of THIS run
            self.current_state = state
            position = 0
            while position < step_count:
                step_index = position + 1
                step = steps[position]
                next_position = position + 1
                try:
                    if self.stop_event.is_set():
                        raise InterruptedError("Macro arrêtée par l'utilisateur")
                    delay_before = self._step_delay(step, "delay_before", "Le délai avant")
                    if delay_before and self.stop_event.wait(delay_before):
                        raise InterruptedError("Macro arrêtée par l'utilisateur")
                    if step.get("action_type") in CONTROL_TYPES:
                        result_message, jump = run_control_step(
                            step, step_index, step_count, state,
                            steps=steps,
                            detect=lambda kind, current: detection.detect(kind, current)[0]
                        )
                        if jump:
                            next_position = jump - 1
                            # short pause: a loop without waiting must not saturate the CPU
                            if self.stop_event.wait(0.01):
                                raise InterruptedError("Macro arrêtée par l'utilisateur")
                    else:
                        self.log_execution(
                            f"Étape {step_index} : {action_label(step.get('action_type', 'program'))}"
                        )
                        result_message = self.execute_action_step(step)
                    delay = self._step_delay(step, "delay", "Le délai après")
                    if delay and self.stop_event.wait(delay):
                        raise InterruptedError("Macro arrêtée par l'utilisateur")
                except Exception as error:
                    if self.stop_event.is_set():
                        raise InterruptedError("Macro arrêtée par l'utilisateur") from error
                    if step.get("continue_on_error", False) and step_index > 1:
                        ignored_errors.append(f"étape {step_index} : {error}")
                        self.log_execution(
                            f"Étape {step_index} en erreur, suite autorisée : {error}",
                            "warning"
                        )
                        position = next_position
                        continue
                    self.log_execution(f"Échec à l'étape {step_index} : {error}", "error")
                    raise RuntimeError(f"Étape {step_index} : {error}") from error
                position = next_position

            if ignored_errors:
                result_message = f"Terminé avec {len(ignored_errors)} étape(s) en erreur"

            self._set_macro_status(f"● {result_message}", "#4ADE80")
            self.log_execution(f"Fin de la macro « {button_name} » : {result_message}")

        except Exception as error:
            stopped = self.stop_event.is_set()
            deactivated = stopped and self.active_toggle_key == key
            outcome_message, status_color, log_level = macro_execution_outcome(
                error, stopped, deactivated
            )
            message = (
                f"« {button_name} » désactivé"
                if deactivated
                else outcome_message
            )
            self.log_execution(
                message if deactivated else f"Macro « {button_name} » interrompue : {message}",
                log_level
            )
            self._set_macro_status(f"● {message}", status_color)
            if not stopped:
                self._show_macro_error("Erreur d'exécution", str(error))
        finally:
            finished_state, self.current_state = self.current_state, None
            if finished_state is not None and finished_state.shared_dirty:
                self.after(0, self._persist_globals)
            self.after(0, lambda: self.set_stop_state("disabled"))
            self.after(0, self._clear_active_toggle)

    def _persist_globals(self):
        self.config_data["global_variables"] = dict(self.shared_variables)
        save_config(self.config_data)

    def show_global_variables(self, parent=None):
        """Global variables window (g_...): list, export, import, clear."""
        owner = parent or self
        window = ctk.CTkToplevel(owner)
        window.title("Variables globales")
        window.geometry("560x430")
        window.minsize(460, 300)
        window.transient(owner)
        window.after(150, lambda: window.winfo_exists() and window.grab_set())

        ctk.CTkLabel(
            window, anchor="w", justify="left", wraplength=520, text_color=T("#9CA3AF", "text"),
            text="Une variable dont le nom commence par « g_ » (ex : g_score) est partagée entre "
                 "toutes les macros et conservée après un redémarrage."
        ).pack(fill="x", padx=20, pady=(16, 6))
        box = ctk.CTkTextbox(window, wrap="none", font=ctk.CTkFont(family="Consolas", size=13))
        box.pack(fill="both", expand=True, padx=20, pady=(0, 8))

        def refresh():
            box.configure(state="normal")
            box.delete("1.0", "end")
            box.insert("1.0", format_globals_for_display(self.shared_variables))
            box.configure(state="disabled")

        def export():
            if not self.shared_variables:
                messagebox.showinfo("Variables globales", "Il n'y a rien à exporter.", parent=window)
                return
            path = filedialog.asksaveasfilename(
                parent=window, title="Exporter les variables globales", defaultextension=".json",
                initialfile="variables_globales.json", filetypes=[("JSON", "*.json")]
            )
            if not path:
                return
            try:
                with open(path, "w", encoding="utf-8") as file:
                    json.dump(serialize_globals(self.shared_variables), file, ensure_ascii=False, indent=2)
            except OSError as error:
                messagebox.showerror("Export impossible", str(error), parent=window)
                return
            self.status_label.configure(
                text=f"● {len(self.shared_variables)} variable(s) globale(s) exportée(s)",
                text_color=T("#4ADE80", "text")
            )

        def import_():
            path = filedialog.askopenfilename(
                parent=window, title="Importer des variables globales",
                filetypes=[("JSON", "*.json"), ("Tous les fichiers", "*.*")]
            )
            if not path:
                return
            try:
                with open(path, encoding="utf-8") as file:
                    imported, ignored = parse_globals(json.load(file))
            except (OSError, ValueError) as error:
                messagebox.showerror("Import impossible", str(error), parent=window)
                return
            if not imported:
                messagebox.showwarning(
                    "Import", "Aucune variable globale valide dans ce fichier "
                              "(le nom doit commencer par « g_ »).", parent=window
                )
                return
            clashes = conflicting_globals(self.shared_variables, imported)
            if clashes and not messagebox.askyesno(
                "Import",
                f"{len(clashes)} variable(s) existent déjà avec une autre valeur "
                f"({', '.join(sorted(clashes)[:5])}{'…' if len(clashes) > 5 else ''}).\n\n"
                "Les remplacer par celles du fichier ?", parent=window
            ):
                imported = remove_conflicting_globals(imported, clashes)
            self.shared_variables.update(imported)
            self._persist_globals()
            refresh()
            note = f" ({ignored} entrée(s) ignorée(s))" if ignored else ""
            self.status_label.configure(
                text=f"● {len(imported)} variable(s) globale(s) importée(s){note}", text_color=T("#4ADE80", "text")
            )

        def clear():
            if self.shared_variables and messagebox.askyesno(
                "Variables globales", "Effacer toutes les variables globales ?", parent=window
            ):
                self.shared_variables.clear()
                self._persist_globals()
                refresh()

        buttons = ctk.CTkFrame(window, fg_color="transparent")
        buttons.pack(fill="x", padx=20, pady=(0, 14))
        for text, command in (("Exporter…", export), ("Importer…", import_), ("Tout effacer", clear)):
            ctk.CTkButton(buttons, text=text, width=110, fg_color=T("#374151"), hover_color=T("#4B5563"),
                          command=command).pack(side="left", padx=(0, 8))
        ctk.CTkButton(buttons, text="Fermer", width=100, command=window.destroy).pack(side="right")
        refresh()

    def _tokens(self, text, url_encode=False):
        """{date}, {presse-papiers}, {var:name}... tokens with the variables of the running macro."""
        state = self.current_state
        return expand_tokens(
            text, url_encode=url_encode,
            variables=state.text_values() if state is not None else None
        )

    # --------------------------------------------------------
    # HISTORY (UNDO / REDO)
    # --------------------------------------------------------

    HISTORY_LIMIT = 60

    def _history_snapshot(self):
        return history_snapshot(self.config_data, DEFAULT_ROWS, DEFAULT_COLUMNS)

    def reset_history(self):
        self.history = [self._history_snapshot()]
        self.history_pos = 0
        self.update_history_buttons()

    def record_history(self):
        """Stores the current state of the grid (called after each change)."""
        snapshot = self._history_snapshot()
        self.history, self.history_pos, changed = append_history(
            self.history, self.history_pos, snapshot, self.HISTORY_LIMIT
        )
        if not changed:
            return
        self.update_history_buttons()

    def commit(self):
        """Saves the configuration AND adds a step to the history."""
        save_config(self.config_data)
        self.record_history()

    def update_history_buttons(self):
        for button, enabled in (
            (getattr(self, "undo_button", None), self.history_pos > 0),
            (getattr(self, "redo_button", None), self.history_pos < len(self.history) - 1),
        ):
            if button is not None:
                button.configure(state="normal" if enabled else "disabled")

    def _restore_history(self, position, message):
        data = history_restore_state(self.history[position])
        self.history_pos = position
        self.config_data["buttons"] = data["buttons"]
        self.config_data["archive"] = data["archive"]
        self.config_data["rows"] = data["rows"]
        self.config_data["columns"] = data["columns"]
        save_config(self.config_data)
        self.unregister_all_hotkeys()
        self.refresh_grid()
        self.register_all_hotkeys()
        self.update_history_buttons()
        self.status_label.configure(text=f"● {message}", text_color=T("#4ADE80", "text"))

    def undo(self):
        if self.history_pos > 0:
            self._restore_history(self.history_pos - 1, "Modification annulée (Ctrl+Y pour rétablir)")

    def redo(self):
        if self.history_pos < len(self.history) - 1:
            self._restore_history(self.history_pos + 1, "Modification rétablie")

    # --------------------------------------------------------
    # BUTTON SEARCH
    # --------------------------------------------------------

    def open_search(self):
        existing = self.search_window
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.focus_force()
                    return
            except tk.TclError:
                pass
        window = ctk.CTkToplevel(self)
        self.search_window = window
        window.title("Rechercher un bouton")
        window.geometry("560x520")
        window.minsize(440, 360)
        window.transient(self)

        query_var = tk.StringVar()
        entry = ctk.CTkEntry(
            window, textvariable=query_var, height=38,
            placeholder_text="🔍 Nom, description, raccourci ou programme…"
        )
        entry.pack(fill="x", padx=18, pady=(18, 8))
        results = ctk.CTkScrollableFrame(window, fg_color=T("#111827"))
        results.pack(fill="both", expand=True, padx=18, pady=(0, 18))

        def go(path):
            window.destroy()
            self.navigate(list(path))

        def run(path, key):
            window.destroy()
            self.navigate(list(path))
            self.execute_button(int(key), tuple(path))

        def populate(*_args):
            for child in results.winfo_children():
                child.destroy()
            found = search_buttons(self.config_data["buttons"], query_var.get())
            if not query_var.get().strip():
                ctk.CTkLabel(results, text="Tape quelques lettres pour retrouver un bouton ou un dossier.",
                             text_color=T("#9CA3AF", "text")).pack(pady=30)
                return
            if not found:
                ctk.CTkLabel(results, text="Aucun résultat.", text_color=T("#9CA3AF", "text")).pack(pady=30)
                return
            for path, key, data in found[:60]:
                row = ctk.CTkFrame(results, fg_color=T("#1F2937"), corner_radius=8)
                row.pack(fill="x", pady=3, padx=2)
                row.grid_columnconfigure(0, weight=1)
                folder = is_folder(data)
                where = " › ".join(["Accueil"] + folder_names(self.config_data["buttons"], list(path)))
                ctk.CTkLabel(
                    row, text=("📁 " if folder else "") + (data.get("name") or "Sans nom"), anchor="w",
                    font=ctk.CTkFont(size=13, weight="bold")
                ).grid(row=0, column=0, sticky="w", padx=12, pady=(8, 0))
                ctk.CTkLabel(
                    row, text=where, anchor="w", text_color=T("#9CA3AF", "text"), font=ctk.CTkFont(size=11)
                ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 8))
                if folder:
                    ctk.CTkButton(
                        row, text="Ouvrir", width=80, height=30,
                        command=lambda p=path, k=key: go(list(p) + [k])
                    ).grid(row=0, column=1, rowspan=2, padx=8)
                else:
                    ctk.CTkButton(
                        row, text="Aller", width=64, height=30, fg_color=T("#374151"),
                        hover_color=T("#4B5563"), command=lambda p=path: go(p)
                    ).grid(row=0, column=1, rowspan=2, padx=(8, 4))
                    ctk.CTkButton(
                        row, text="▶ Lancer", width=80, height=30,
                        command=lambda p=path, k=key: run(p, k)
                    ).grid(row=0, column=2, rowspan=2, padx=(0, 8))

        query_var.trace_add("write", populate)
        populate()
        window.bind("<Escape>", lambda _e: window.destroy())
        window.after(120, entry.focus_set)

    # --------------------------------------------------------
    # AUTOMATIC TRIGGERS
    # --------------------------------------------------------

    def start_trigger_scheduler(self):
        self._trigger_states = {}
        self._trigger_pending = []
        self._trigger_started = time.monotonic()
        self._trigger_processes = None
        self._trigger_processes_busy = False
        self._trigger_processes_at = 0.0
        self._trigger_signals = {}
        self._signals_busy = False
        self._signals_at = 0.0
        self._signals_round = 0
        self.after(1000, self._trigger_tick)
        self._live_texts = {}
        self.after(1000, self._live_tick)

    def _sync_volume(self):
        """Follows a volume changed elsewhere (keyboard, Windows mixer, another program)."""
        widgets = [w for w in getattr(self, "_volume_widgets", []) if w.winfo_exists()]
        if (not widgets or getattr(self, "_volume_reading", False)
                or time.monotonic() - getattr(self, "_volume_set_at", 0) < 1.5
                or small_screen.mouse_is_down()):
            return
        self._volume_reading = True

        def show(level):
            for widget in widgets:
                if not widget.winfo_exists():
                    continue
                slider = getattr(widget, "slider", None)
                shown = slider.get() if slider else widget.value
                if shown is None or round(shown) != level:
                    widget.set_value(level)

        def read():
            try:
                from system_actions import get_system_volume_percent
                level = get_system_volume_percent()
                self.after(0, lambda: show(level))
            except Exception:
                pass
            finally:
                self._volume_reading = False

        threading.Thread(target=read, daemon=True).start()

    def _live_tick(self):
        """Updates every second the volume levels and the buttons with a dynamic token."""
        try:
            self._sync_volume()
            buttons = self.current_buttons()
            seen = set()
            for index, widget in list(self.button_widgets.items()):
                data = buttons.get(str(index))
                if not data or is_folder(data) or not has_live_tokens(data.get("name", "")):
                    continue
                seen.add(index)
                image, text_size, text = self.build_button_face(
                    data, self.button_width, self.button_height
                )
                if image is not None:
                    continue  # a button with an image keeps its rendering (dynamic text not handled)
                if data.get("knob") or data.get("slider"):
                    continue
                if self._live_texts.get(index) != (text, text_size):
                    self._live_texts[index] = (text, text_size)
                    widget.configure(text=text, font=self._ctk_font(text_size))
            for index in [i for i in self._live_texts if i not in seen]:
                del self._live_texts[index]
        except Exception:
            pass  # a button being rebuilt: retry on the next second
        finally:
            self.after(1000, self._live_tick)

    def _trigger_tick(self):
        try:
            self.run_trigger_tick(datetime.datetime.now(), time.monotonic() - self._trigger_started)
        except Exception as error:
            self.log_execution(f"Déclencheurs : {error}", "warning")
        finally:
            self.after(1000, self._trigger_tick)

    def _refresh_processes(self):
        """List of programs updated in the background (tasklist is slow)."""
        if self._trigger_processes_busy or time.monotonic() - self._trigger_processes_at < 3:
            return
        self._trigger_processes_busy = True

        def worker():
            try:
                names = process_names()
            except Exception:
                names = None
            self._trigger_processes = names
            self._trigger_processes_at = time.monotonic()
            self._trigger_processes_busy = False

        threading.Thread(target=worker, daemon=True).start()

    def _refresh_signals(self, targets):
        """Measures sound / reads the screen in the background (sound every second, text every 3 s)."""
        if self._signals_busy or time.monotonic() - self._signals_at < 1:
            return
        self._signals_busy = True
        self._signals_round += 1
        read_text = self._signals_round % 3 == 1
        items = [(key, dict(trigger)) for key, trigger in targets]

        def worker():
            results = dict(self._trigger_signals)
            for key, trigger in items:
                try:
                    if trigger["type"] == "sound":
                        results[key] = detection.detect("sound", trigger_logic.sound_step(trigger))[0]
                    elif trigger["type"] == "clipboard":
                        results[key] = get_clipboard_text()
                    elif read_text or key not in results:
                        results[key] = detection.detect("text", trigger_logic.text_step(trigger))[0]
                except Exception:
                    results[key] = None
            self._trigger_signals = results
            self._signals_at = time.monotonic()
            self._signals_busy = False

        threading.Thread(target=worker, daemon=True).start()

    def run_trigger_tick(self, now, uptime):
        """One scheduler pass: finds the due triggers then runs the pending ones."""
        if not self.config_data.get("triggers_enabled", True):
            return
        entries = trigger_logic.collect_trigger_entries(self.config_data["buttons"])
        if entries:
            titles = None
            if any(trigger_logic.needs_windows(item[4]) for item in entries):
                try:
                    titles = window_titles()
                except Exception:
                    titles = None
            processes = None
            if any(trigger_logic.needs_processes(item[4]) for item in entries):
                self._refresh_processes()
                processes = self._trigger_processes
            targets = trigger_logic.signal_targets(entries)
            if targets:
                self._refresh_signals(targets)
            for path, key, data, number, trigger in entries:
                state = self._trigger_states.setdefault((tuple(path), key, number), {})
                signal = self._trigger_signals.get((tuple(path), key, number))
                if trigger_logic.is_due(trigger, state, now, uptime, processes, titles, signal):
                    self._trigger_pending.append((time.monotonic(), tuple(path), key, data, trigger))
                    if trigger.get("type") == "once":
                        trigger["done"] = True  # does not fire again at the next startup
                        save_config(self.config_data)

        # one run at a time, when no macro is running (30 s of patience)
        self._trigger_pending = trigger_logic.prune_pending(
            self._trigger_pending,
            time.monotonic(),
        )
        macro_running = bool(
            self.active_macro_thread and self.active_macro_thread.is_alive()
        )
        if trigger_logic.can_start_pending(self._trigger_pending, macro_running):
            _at, path, key, data, trigger = self._trigger_pending.pop(0)
            self.log_execution(
                f"Déclencheur automatique : « {data.get('name', 'Bouton')} » "
                f"({trigger_logic.describe(trigger)})",
                "info"
            )
            self.execute_button(int(key), path)

    # --------------------------------------------------------
    # FILE DRAG AND DROP
    # --------------------------------------------------------

    def setup_file_drop(self):
        """Drop an .exe, a shortcut, a script, a folder... on the window to create a button. Uses the
        small "windnd" library (pip install windnd); without it, the rest of the application works
        normally."""
        self.file_drop_enabled = False
        try:
            import windnd  # type: ignore[import-not-found]  # pyright: ignore[reportMissingImports]
        except ImportError:
            return
        try:
            windnd.hook_dropfiles(self, func=self._on_files_dropped, force_unicode=True)
            self.file_drop_enabled = True
        except Exception as error:
            self.log_execution(f"Glisser-déposer de fichiers indisponible : {error}", "warning")

    def _on_files_dropped(self, files):
        paths = decode_dropped_paths(files)
        if paths:
            self.after(0, lambda: self.handle_dropped_files(paths))

    def slot_under_cursor(self):
        """Grid slot under the cursor (or None)."""
        try:
            cursor_x, cursor_y = get_cursor_position()
        except Exception:
            return None
        for index, widget in self.slot_widgets.items():
            try:
                left, top = widget.winfo_rootx(), widget.winfo_rooty()
                if left <= cursor_x <= left + widget.winfo_width() \
                        and top <= cursor_y <= top + widget.winfo_height():
                    return index
            except tk.TclError:
                continue
        return None

    def handle_dropped_files(self, paths):
        buttons = self.current_buttons()
        preferred = self.slot_under_cursor()
        destination, destination_path, preferred = dropped_destination(
            buttons, self.current_path, preferred
        )

        created = 0
        new_buttons = []
        for path in paths:
            slot = preferred if preferred is not None and str(preferred) not in destination \
                else free_slot(destination, self.total_slots(), destination_path)
            preferred = None
            if slot is None:
                messagebox.showinfo(
                    "Grille pleine",
                    f"{created} bouton(s) créé(s) ; il n'y a plus d'emplacement libre pour les autres."
                )
                break
            button = build_dropped_button(path)
            destination[str(slot)] = button
            if not os.path.isdir(path):
                new_buttons.append((button, path))
            created += 1
        if created:
            self._after_structure_change(
                f"{created} bouton(s) créé(s) à partir des fichiers déposés"
            )
            if new_buttons:
                self._fetch_icons_in_background(new_buttons)

    def _fetch_icons_in_background(self, items):
        """Adds the icon of each dropped program (PowerShell, about 1 s per file)."""
        def worker():
            changed = False
            for button, path in items:
                try:
                    button["image"] = extract_icon(path, self.icons_dir())
                    changed = True
                except Exception:
                    continue
            if changed:
                try:
                    self.after(0, self._apply_new_icons)
                except RuntimeError:
                    pass

        threading.Thread(target=worker, daemon=True).start()

    def _apply_new_icons(self):
        self.commit()
        self.refresh_grid()

    # --------------------------------------------------------
    # EXPORT / IMPORT OF A FOLDER
    # --------------------------------------------------------

    def export_folder(self, index):
        folder = self.current_buttons().get(str(index))
        if not is_folder(folder):
            return
        name = folder.get("name", "Dossier")
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Exporter le dossier",
            defaultextension=".json",
            initialfile=f"{name}.json",
            filetypes=[("Dossier StreamDeck Emkytods", "*.json")]
        )
        if not path:
            return
        try:
            payload = export_folder_payload(
                folder,
                self.config_data.get("rows", DEFAULT_ROWS),
                self.config_data.get("columns", DEFAULT_COLUMNS),
                APP_NAME,
                APP_VERSION
            )
            with open(path, "w", encoding="utf-8") as file:
                json.dump(payload, file, indent=4, ensure_ascii=False)
        except (OSError, ValueError) as error:
            messagebox.showerror("Export impossible", str(error))
            return
        self.status_label.configure(
            text=f"● Dossier « {name} » exporté ({count_buttons(folder.get('children', {}))} bouton(s))",
            text_color=T("#4ADE80", "text")
        )

    def import_folder(self):
        if len(self.current_path) >= MAX_DEPTH:
            messagebox.showinfo(
                "Dossiers trop imbriqués",
                f"Les dossiers ne peuvent pas dépasser {MAX_DEPTH} niveaux."
            )
            return
        path = filedialog.askopenfilename(
            parent=self,
            title="Importer un dossier",
            filetypes=[("Dossier StreamDeck Emkytods", "*.json"), ("Tous les fichiers", "*.*")]
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as file:
                payload = json.load(file)
            existing = {
                self.normalize_saved_hotkey(data.get("hotkey", ""))
                for _p, _k, data in walk(self.config_data["buttons"])
                if not is_folder(data)
            } - {""}
            folder, overflow, removed = prepare_import(
                payload,
                self.config_data.get("rows", DEFAULT_ROWS),
                self.config_data.get("columns", DEFAULT_COLUMNS),
                existing,
                self.normalize_saved_hotkey,
                current_depth=len(self.current_path)
            )
        except (OSError, ValueError) as error:
            messagebox.showerror("Import impossible", str(error))
            return

        disabled_triggers = disable_triggers({"0": folder})
        risky = count_risky_steps({"buttons": {"0": folder}})
        if risky and not messagebox.askyesno(
            "Dossier importé : vérifie sa source",
            f"Ce dossier contient {risky} étape(s) qui lancent des programmes, des commandes, "
            "ferment des programmes ou pilotent l'alimentation de l'ordinateur.\n\n"
            "Importe-le seulement si tu fais confiance à la personne qui te l'a envoyé. Continuer ?"
        ):
            return
        slot = self._next_free_slot()
        if slot is None:
            return
        self.current_buttons()[str(slot)] = folder
        archive = self.config_data.setdefault("archive", [])
        for old_index, old_path, data in overflow:
            archive.append({
                "original_index": old_index,
                "original_path": [str(key) for key in self.current_path] + [str(slot)] + list(old_path),
                "data": data
            })
        notes = []
        if removed:
            notes.append(f"{removed} raccourci(s) déjà utilisé(s) retiré(s)")
        if disabled_triggers:
            notes.append(f"{disabled_triggers} déclencheur(s) automatique(s) désactivé(s)")
        if overflow:
            notes.append(f"{len(overflow)} bouton(s) archivé(s) faute de place")
        self._after_structure_change(
            f"Dossier « {folder.get('name', 'Dossier')} » importé"
            + (f" ({', '.join(notes)})" if notes else "")
        )

    # --------------------------------------------------------
    # ADD / DELETE
    # --------------------------------------------------------

    def add_button_at(self, index):

        if str(index) in self.current_buttons():
            self.open_button_editor(index)
        else:
            self.open_button_editor(index, is_new=True)

    def _next_free_slot(self):
        slot = free_slot(self.current_buttons(), self.total_slots(), self.current_path)
        if slot is None:
            messagebox.showinfo(
                "Grille pleine",
                "Tous les emplacements sont déjà utilisés.\n"
                "Augmente le nombre de lignes ou de colonnes dans les paramètres."
            )
        return slot

    def add_new_button(self):
        slot = self._next_free_slot()
        if slot is not None:
            self.open_button_editor(slot, is_new=True)

    def add_new_folder(self):
        if len(self.current_path) >= MAX_DEPTH:
            messagebox.showinfo(
                "Dossiers trop imbriqués",
                f"Les dossiers ne peuvent pas dépasser {MAX_DEPTH} niveaux."
            )
            return
        slot = self._next_free_slot()
        if slot is not None:
            self.open_button_editor(slot, is_new=True, as_folder=True)

    def delete_button(self, index):

        buttons = self.current_buttons()
        data = buttons.get(str(index))

        if not data:
            return

        question = f"Supprimer « {data.get('name', 'Bouton')} » ?"
        if is_folder(data):
            inside = count_buttons(data.get("children", {}))
            question = (
                f"Supprimer le dossier « {data.get('name', 'Dossier')} » "
                f"et les {inside} bouton(s) qu'il contient ?\n\n"
                "(Tu peux aussi l'archiver pour le garder de côté.)"
            )
        if messagebox.askyesno("Supprimer", question):
            del buttons[str(index)]
            self.commit()
            self.unregister_all_hotkeys()
            self.refresh_grid()
            self.register_all_hotkeys()

    def archive_button_at(self, index):
        buttons = self.current_buttons()
        data = buttons.get(str(index))

        if not data:
            return

        archive = self.config_data.setdefault("archive", [])
        archive.append({
            "original_index": index,
            "original_path": list(self.current_path),
            "data": data
        })
        del buttons[str(index)]
        self.commit()
        self.unregister_all_hotkeys()
        self.refresh_grid()
        self.register_all_hotkeys()

    def open_archive(self):
        archive = self.config_data.setdefault("archive", [])
        archive_window = ctk.CTkToplevel(self)
        archive_window.title("Archives")
        archive_window.geometry("520x500")
        archive_window.minsize(420, 350)
        archive_window.grab_set()

        ctk.CTkLabel(
            archive_window,
            text="Boutons archivés",
            font=ctk.CTkFont(size=21, weight="bold")
        ).pack(pady=(20, 5))

        list_frame = ctk.CTkScrollableFrame(archive_window)
        list_frame.pack(fill="both", expand=True, padx=20, pady=15)

        if not archive:
            ctk.CTkLabel(
                list_frame,
                text="Aucun bouton archivé.",
                text_color=T("#9CA3AF", "text")
            ).pack(pady=25)
            ctk.CTkButton(
                archive_window,
                text="Fermer",
                command=archive_window.destroy
            ).pack(pady=(0, 15))
            return

        for archive_index, item in enumerate(archive):
            data = item.get("data", {})
            row = ctk.CTkFrame(list_frame, fg_color=T("#1F2937"))
            row.pack(fill="x", pady=5)

            ctk.CTkLabel(
                row,
                text=data.get("name", "Bouton"),
                anchor="w"
            ).pack(side="left", padx=12, pady=10, fill="x", expand=True)

            ctk.CTkButton(
                row,
                text="Supprimer",
                width=90,
                fg_color=T("#7F1D1D"),
                hover_color=T("#991B1B"),
                command=lambda i=archive_index, w=archive_window: self.delete_archived_button(i, w)
            ).pack(side="right", padx=(0, 10), pady=7)

            ctk.CTkButton(
                row,
                text="Restaurer",
                width=100,
                command=lambda i=archive_index, w=archive_window: self.restore_archived_button(i, w)
            ).pack(side="right", padx=10, pady=7)

    def restore_archived_button(self, archive_index, archive_window):
        archive = self.config_data.setdefault("archive", [])
        if archive_index >= len(archive):
            return

        item = archive[archive_index]
        preferred_index = item.get("original_index", 0)
        total_slots = self.total_slots()
        # Put the button back in its original folder if it still exists
        original_path = [str(key) for key in item.get("original_path", [])]
        destination_path = original_path if self.buttons_at(original_path) is not None else []
        destination = self.buttons_at(destination_path)
        target_index = preferred_index

        target_index = archive_restore_slot(
            destination,
            destination_path,
            target_index,
            total_slots,
        )

        if target_index is None:
            messagebox.showinfo(
                "Grille pleine",
                "Libère un emplacement avant de restaurer ce bouton."
            )
            return

        destination[str(target_index)] = item.get("data", {})
        del archive[archive_index]
        self.commit()
        self.unregister_all_hotkeys()
        self.refresh_grid()
        self.register_all_hotkeys()
        archive_window.destroy()

    # --------------------------------------------------------
    # CONTEXT MENU
    # --------------------------------------------------------

    def duplicate_button(self, index):
        buttons = self.current_buttons()
        data = buttons.get(str(index))
        if not data:
            return

        target_index = free_slot(buttons, self.total_slots(), self.current_path, after=index)
        if target_index is None:
            messagebox.showinfo(
                "Grille pleine",
                "Libère un emplacement ou agrandis la grille pour dupliquer ce bouton."
            )
            return

        copy = duplicate_button_data(data)
        buttons[str(target_index)] = copy
        self.commit()
        self.unregister_all_hotkeys()
        self.refresh_grid()
        self.register_all_hotkeys()
        self.status_label.configure(
            text=f"● Bouton dupliqué à l'emplacement #{target_index + 1}",
            text_color=T("#4ADE80", "text")
        )

    def delete_archived_button(self, archive_index, archive_window):
        archive = self.config_data.setdefault("archive", [])
        if archive_index >= len(archive):
            return
        name = archive[archive_index].get("data", {}).get("name", "Bouton")
        if not messagebox.askyesno(
            "Supprimer définitivement",
            f"Supprimer définitivement « {name} » des archives ?",
            parent=archive_window
        ):
            return
        del archive[archive_index]
        self.commit()
        archive_window.destroy()
        self.open_archive()

    def open_context_menu(self, event, index):

        buttons = self.current_buttons()
        data = buttons.get(str(index)) or {}
        folder = is_folder(data)
        style = {
            "tearoff": 0,
            "bg": "#1F2937",
            "fg": "white",
            "activebackground": "#2563EB",
            "activeforeground": "white"
        }
        menu = tk.Menu(self, **style)

        other_folders = movable_folders(buttons, index)
        for action in context_menu_actions(folder, bool(other_folders or self.current_path)):
            if action == "Ouvrir le dossier":
                menu.add_command(label=action, command=lambda: self.open_folder_at(index))
            elif action == "Tester":
                menu.add_command(label=action, command=lambda: self.execute_button(index))
            elif action == "Modifier":
                menu.add_command(label=action, command=lambda: self.open_button_editor(index))
            elif action == "Dupliquer":
                menu.add_command(label=action, command=lambda: self.duplicate_button(index))
            elif action == "Ranger dans…":
                move_menu = tk.Menu(menu, **style)
                for key, item in other_folders:
                    move_menu.add_command(
                        label=f"📁 {item.get('name', 'Dossier')}",
                        command=lambda k=int(key): self.move_into_folder(index, k)
                    )
                if self.current_path:
                    if other_folders:
                        move_menu.add_separator()
                    move_menu.add_command(
                        label="⬆ Dossier parent",
                        command=lambda: self.move_to_parent(index)
                    )
                menu.add_cascade(label=action, menu=move_menu)
            elif action == "Exporter ce dossier…":
                menu.add_command(label=action, command=lambda: self.export_folder(index))
            elif action == "Archiver":
                menu.add_command(label=action, command=lambda: self.archive_button_at(index))
            elif action == "Supprimer":
                menu.add_separator()
                menu.add_command(label=action, command=lambda: self.delete_button(index))

        small_screen.take_focus(self)  # otherwise the menu would not close by clicking elsewhere
        menu.tk_popup(event.x_root, event.y_root)

    # --------------------------------------------------------
    # BUTTON EDITOR
    # --------------------------------------------------------

    def open_button_editor(self, index, is_new=False, as_folder=False):

        edit_path = list(self.current_path)
        edit_buttons = self.buttons_at(edit_path)
        if edit_buttons is None:
            edit_path, edit_buttons = [], self.config_data["buttons"]
        existing = edit_buttons.get(str(index))
        if is_locked(existing) and tuple(edit_path + [str(index)]) not in self.unlocked_folders:
            password = simpledialog.askstring(
                "Dossier verrouillé",
                f"Mot de passe pour modifier « {existing.get('name', 'Dossier')} » :",
                show="*", parent=self
            )
            if password is None or not verify_password(password, existing["password"]):
                if password is not None:
                    messagebox.showwarning("Mot de passe incorrect", "Ce mot de passe n'est pas le bon.")
                return
        is_folder_button = is_folder(existing) if existing else as_folder
        data = existing or button_editor_defaults(as_folder)

        form_title, window_title = button_editor_title(is_new, is_folder_button)
        editor = ctk.CTkToplevel(self)
        editor.title(window_title)
        editor.geometry("820x900")
        editor.minsize(720, 720)
        editor.resizable(True, True)
        editor.grab_set()

        form_frame = ctk.CTkScrollableFrame(
            editor,
            fg_color="transparent"
        )
        form_frame.pack(fill="both", expand=True, padx=10, pady=(10, 0))

        # Title
        ctk.CTkLabel(
            form_frame,
            text=form_title,
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(pady=(15, 5))

        ctk.CTkLabel(
            form_frame,
            text=editor_location_text(index, self.config_data["buttons"], edit_path),
            text_color=T("#9CA3AF", "text")
        ).pack(pady=(0, 10))

        button_label, folder_label = i18n.tr("Bouton d'actions"), i18n.tr("Dossier")
        knob_label, slider_label = i18n.tr("Molette"), i18n.tr("Curseur")
        type_var = tk.StringVar(
            value={
                "folder": folder_label,
                "slider": slider_label,
                "knob": knob_label,
                "button": button_label,
            }[button_editor_kind(data, is_folder_button)]
        )
        if is_new or not is_folder_button:  # an existing folder does not change its nature
            ctk.CTkSegmentedButton(
                form_frame,
                values=[button_label, folder_label, knob_label, slider_label] if is_new
                else [button_label, knob_label, slider_label],
                variable=type_var,
                height=34
            ).pack(padx=35, pady=(0, 12))
        if is_new:
            if not is_folder_button and not self.compact:
                guide = ctk.CTkFrame(form_frame, fg_color=T("#172033"), corner_radius=10)
                guide.pack(fill="x", padx=35, pady=(0, 14))
                ctk.CTkLabel(
                    guide,
                    text="Pour créer un bouton :  ① donne-lui un nom   ② choisis ce qu'il fait "
                         "(lancer un programme, ouvrir un site, un raccourci…)   ③ Enregistrer.\n"
                         "Astuce : tu peux enchaîner plusieurs étapes dans la même séquence.",
                    justify="left",
                    anchor="w",
                    wraplength=690,
                    text_color=T("#9CA3AF", "text"),
                    font=ctk.CTkFont(size=11)
                ).pack(fill="x", padx=14, pady=10)

        # Live preview, at the real size of the grid buttons
        preview_width, preview_height = editor_preview_size(
            self.button_width, self.button_height, self.compact
        )
        # Preview on the left, colours and text size on the right: adjust without scrolling
        appearance_row = ctk.CTkFrame(form_frame, fg_color="transparent")
        appearance_row.pack(fill="x", padx=35, pady=(0, 18))
        preview_holder = ctk.CTkFrame(appearance_row, fg_color=T("#0B1120"), corner_radius=12)
        preview_holder.pack(side="top" if self.compact else "left", anchor="n")
        appearance_panel = ctk.CTkFrame(appearance_row, fg_color="transparent")
        appearance_panel.pack(
            side="top" if self.compact else "left", fill="x", expand=True, anchor="n",
            padx=0 if self.compact else (18, 0), pady=(12, 0) if self.compact else 0
        )
        ctk.CTkLabel(
            preview_holder,
            text="Aperçu",
            text_color=T("#6B7280", "text"),
            font=ctk.CTkFont(size=11)
        ).pack(pady=(8, 0))
        preview_slot = ctk.CTkFrame(preview_holder, fg_color="transparent")
        preview_slot.pack(padx=30, pady=(6, 16))
        preview_button = ctk.CTkButton(
            preview_slot,
            text="",
            width=preview_width,
            height=preview_height,
            corner_radius=14,
            hover=False,
            command=lambda: None
        )
        preview_button.pack()
        extra_preview = {"widget": None}

        # Name
        ctk.CTkLabel(
            form_frame,
            text="Nom du bouton",
            anchor="w"
        ).pack(fill="x", padx=35)

        name_entry = ctk.CTkEntry(
            form_frame,
            height=38,
            placeholder_text=button_editor_name_placeholder(is_folder_button)
        )
        name_entry.pack(fill="x", padx=35, pady=(5, 15))
        if data.get("name"):
            name_entry.insert(0, data["name"])

        # Description
        ctk.CTkLabel(
            form_frame,
            text="Description",
            anchor="w"
        ).pack(fill="x", padx=35)

        description_entry = ctk.CTkEntry(
            form_frame,
            height=38,
            placeholder_text="Description affichée au survol"
        )
        description_entry.pack(fill="x", padx=35, pady=(5, 15))
        if data.get("description"):
            description_entry.insert(0, data["description"])

        current_action_type = data.get("action_type", "program")

        def suggest_name(path):
            """Name (and icon) suggested automatically when a file is chosen."""
            if not name_entry.get().strip():
                suggestion = os.path.splitext(os.path.basename(path.rstrip("\\/")))[0]
                if suggestion:
                    name_entry.insert(0, suggestion)
                    update_preview()
            if not image_var.get().strip():
                fetch_icon(False)

        def fetch_icon(forced):
            """Extracts the icon of the program of the 1st step (in the background: may take 1-2 s)."""
            first = step_list.steps[0] if step_list.steps else {}
            target = None
            if first.get("action_type") == "program" and str(first.get("action", "")).strip():
                try:
                    found, _arguments, kind = resolve_program(first["action"])
                    target = found if kind == "file" else None
                except (FileNotFoundError, ValueError):
                    target = None
            if not target:
                if forced:
                    messagebox.showinfo(
                        "Icône du programme",
                        "Choisis d'abord un programme dans la première étape (« Lancer un programme »).",
                        parent=editor
                    )
                return
            result = {}

            def worker():
                try:
                    result["icon"] = extract_icon(target, self.icons_dir())
                except Exception as error:
                    result["error"] = error
                try:
                    editor.after(0, finish)
                except (tk.TclError, RuntimeError):
                    pass

            def finish():
                try:
                    if not editor.winfo_exists():
                        return
                except tk.TclError:
                    return
                if "icon" in result:
                    if forced or not image_var.get().strip():
                        image_var.set(result["icon"])
                        image_full_var.set(False)
                        update_preview()
                elif forced:
                    messagebox.showwarning(
                        "Icône du programme", str(result.get("error")), parent=editor
                    )

            threading.Thread(target=worker, daemon=True).start()

        # Action sequence: each step runs from top to bottom.
        sequence_section = ctk.CTkFrame(form_frame, fg_color="transparent")
        ctk.CTkLabel(
            sequence_section,
            text="Séquence du bouton",
            anchor="w",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(fill="x", padx=35, pady=(18, 2))

        ctk.CTkLabel(
            sequence_section,
            text="Les étapes sont exécutées dans cet ordre. Clique sur le nom d'une action pour la "
                 "changer ; ajoute un délai dans « Délais et options » si une étape doit patienter.",
            anchor="w",
            justify="left",
            wraplength=700,
            text_color=T("#9CA3AF", "text")
        ).pack(fill="x", padx=35, pady=(0, 10))

        if existing is not None and "steps" in existing:
            initial_steps = existing.get("steps") or []
        else:
            initial_steps = [{
                "action_type": "",
                "action": "",
                "delay": 0,
                "continue_on_error": False
            }]
        step_list = StepListEditor(
            sequence_section, self, editor, initial_steps, on_first_path=suggest_name
        )
        step_list.pack(fill="x", padx=25, pady=(0, 15))

        password_section = ctk.CTkFrame(form_frame, fg_color="transparent")
        locked_existing = is_locked(existing)
        ctk.CTkLabel(
            password_section,
            text="Mot de passe du dossier (optionnel)" if not locked_existing
            else "Nouveau mot de passe (laisse vide pour garder l'actuel)",
            anchor="w"
        ).pack(fill="x", padx=35, pady=(4, 0))
        password_entry = ctk.CTkEntry(password_section, height=36, show="•")
        password_entry.pack(fill="x", padx=35, pady=(5, 4))
        remove_password_var = tk.BooleanVar(value=False)
        if locked_existing:
            ctk.CTkCheckBox(
                password_section, text="Retirer le mot de passe", variable=remove_password_var
            ).pack(anchor="w", padx=35, pady=(0, 4))
        ctk.CTkLabel(
            password_section,
            text="Le mot de passe protège l'ouverture du dossier dans l'application (il est "
                 "redemandé quand tu en sors). Il ne chiffre pas le fichier de configuration et "
                 "n'empêche pas les raccourcis de fonctionner.",
            anchor="w", justify="left", wraplength=690, text_color=T("#6B7280", "text"),
            font=ctk.CTkFont(size=10)
        ).pack(fill="x", padx=35, pady=(0, 12))

        folder_note = ctk.CTkLabel(
            form_frame,
            text="Ce dossier regroupe d'autres boutons : ouvre-le dans la grille pour les ajouter. "
                 "Un bouton « Retour » est ajouté automatiquement dans chaque dossier, et le "
                 "chemin actuel s'affiche en haut de la fenêtre.",
            anchor="w",
            justify="left",
            wraplength=700,
            text_color=T("#9CA3AF", "text")
        )

        # Keyboard key
        hotkey_section = ctk.CTkFrame(form_frame, fg_color="transparent")
        ctk.CTkLabel(
            hotkey_section,
            text="Touche de raccourci (optionnel)",
            anchor="w"
        ).pack(fill="x", padx=35, pady=(15, 0))

        hotkey_frame = ctk.CTkFrame(
            hotkey_section,
            fg_color="transparent"
        )
        hotkey_frame.pack(fill="x", padx=35, pady=(5, 15))

        hotkey_var = tk.StringVar(value=data.get("hotkey", ""))

        hotkey_entry = ctk.CTkEntry(
            hotkey_frame,
            textvariable=hotkey_var,
            height=38,
            state="readonly"
        )
        hotkey_entry.pack(side="left", fill="x", expand=True)

        def capture_hotkey():
            self.capture_hotkey_dialog(editor, hotkey_var.set)

        ctk.CTkButton(
            hotkey_frame,
            text="Capturer",
            width=100,
            height=38,
            command=capture_hotkey
        ).pack(side="right", padx=(10, 0))

        ctk.CTkButton(
            hotkey_frame,
            text="Effacer",
            width=80,
            height=38,
            fg_color=T("#7F1D1D"),
            hover_color=T("#991B1B"),
            command=lambda: hotkey_var.set("")
        ).pack(side="right", padx=(10, 0))

        trigger_list = TriggerListEditor(
            form_frame, (existing or {}).get("triggers"), window=editor
        )

        # Anchor: the type-specific sections (sequence, shortcut, folder note)
        # are shown just before it
        appearance_anchor = ctk.CTkFrame(form_frame, height=1, fg_color="transparent")
        appearance_anchor.pack(fill="x")

        def apply_type(*_args):
            folder_now = type_var.get() == folder_label
            for widget in (folder_note, password_section, sequence_section, hotkey_section,
                           trigger_list, knob_frame, slider_frame):
                widget.pack_forget()
            if folder_now:
                folder_note.pack(fill="x", padx=35, pady=(6, 10), before=appearance_anchor)
                password_section.pack(fill="x", before=appearance_anchor)
            elif type_var.get() == slider_label:
                slider_frame.pack(fill="x", padx=35, pady=(0, 10), before=appearance_anchor)
            else:
                if type_var.get() == knob_label:
                    knob_frame.pack(fill="x", padx=35, pady=(0, 10), before=appearance_anchor)
                sequence_section.pack(fill="x", before=appearance_anchor)
                hotkey_section.pack(fill="x", before=appearance_anchor)
                trigger_list.pack(fill="x", before=appearance_anchor)
            step_list.set_tall(type_var.get() == button_label)
            name_entry.configure(
                placeholder_text="Ex : Jeux, Bureau, Montage…" if folder_now
                else "Ex : Photoshop, Arduino IDE..."
            )
            if is_new and color_var.get() in ("#2563EB", "#B45309"):
                color_var.set("#B45309" if folder_now else "#2563EB")
                color_preview.configure(fg_color=color_var.get())
            update_preview()

        # Colour
        ctk.CTkLabel(
            appearance_panel,
            text="Couleur du bouton",
            anchor="w"
        ).pack(fill="x")

        color_var = tk.StringVar(value=data.get("color", "#2563EB"))

        color_frame = ctk.CTkFrame(
            appearance_panel,
            fg_color="transparent"
        )
        color_frame.pack(fill="x", pady=(4, 10))

        color_preview = ctk.CTkFrame(
            color_frame,
            width=40,
            height=35,
            fg_color=color_var.get(),
            corner_radius=8
        )
        color_preview.pack(side="left")

        def choose_color():

            selected = colorchooser.askcolor(
                initialcolor=color_var.get(),
                title="Choisir une couleur"
            )

            if selected and selected[1]:
                color_var.set(selected[1])
                color_preview.configure(fg_color=selected[1])

        ctk.CTkButton(
            color_frame,
            text="Choisir une couleur",
            command=choose_color,
            height=35
        ).pack(side="left", padx=10)

        # Text colour
        ctk.CTkLabel(
            appearance_panel,
            text="Couleur du texte",
            anchor="w"
        ).pack(fill="x")

        text_color_var = tk.StringVar(value=data.get("text_color", "#FFFFFF"))
        text_color_frame = ctk.CTkFrame(
            appearance_panel,
            fg_color="transparent"
        )
        text_color_frame.pack(fill="x", pady=(4, 10))

        text_color_preview = ctk.CTkFrame(
            text_color_frame,
            width=40,
            height=35,
            fg_color=text_color_var.get(),
            corner_radius=8
        )
        text_color_preview.pack(side="left")

        def choose_text_color():
            selected = colorchooser.askcolor(
                initialcolor=text_color_var.get(),
                title="Choisir la couleur du texte"
            )

            if selected and selected[1]:
                text_color_var.set(selected[1])
                text_color_preview.configure(fg_color=selected[1])

        ctk.CTkButton(
            text_color_frame,
            text="Choisir la couleur du texte",
            command=choose_text_color,
            height=35
        ).pack(side="left", padx=10)

        # Text size
        text_auto_var = tk.BooleanVar(value=bool(data.get("text_auto", True)))

        def update_text_size_state():
            text_size_entry.configure(
                state="disabled" if text_auto_var.get() else "normal"
            )
            update_preview()

        ctk.CTkCheckBox(
            appearance_panel,
            text="Taille du texte automatique",
            variable=text_auto_var,
            onvalue=True,
            offvalue=False,
            command=update_text_size_state
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            appearance_panel,
            text="Taille manuelle (8 à 48)",
            anchor="w"
        ).pack(fill="x")

        text_size_entry = ctk.CTkEntry(
            appearance_panel,
            height=35,
            placeholder_text="Exemple : 14"
        )
        text_size_entry.pack(fill="x", pady=(4, 10))
        text_size_entry.insert(0, str(data.get("text_size", 14)))

        # Image
        ctk.CTkLabel(
            form_frame,
            text="Image du bouton (optionnel)",
            anchor="w"
        ).pack(fill="x", padx=35)

        image_var = tk.StringVar(value=data.get("image", ""))
        image_full_var = tk.BooleanVar(value=bool(data.get("image_full", False)))

        image_frame = ctk.CTkFrame(
            form_frame,
            fg_color="transparent"
        )
        image_frame.pack(fill="x", padx=35, pady=(5, 15))

        image_entry = ctk.CTkEntry(
            image_frame,
            textvariable=image_var,
            height=35
        )
        image_entry.pack(side="left", fill="x", expand=True)

        def choose_image():

            path = filedialog.askopenfilename(
                title="Choisir une image",
                filetypes=[
                    ("Images", "*.png *.jpg *.jpeg *.webp"),
                    ("Tous les fichiers", "*.*")
                ]
            )

            if path:
                image_var.set(path)

        ctk.CTkButton(
            image_frame,
            text="Parcourir",
            width=90,
            height=35,
            command=choose_image
        ).pack(side="right", padx=(10, 0))
        ctk.CTkButton(
            image_frame,
            text="🖼 Icône du programme",
            width=160,
            height=35,
            fg_color=T("#374151"),
            hover_color=T("#4B5563"),
            command=lambda: fetch_icon(True)
        ).pack(side="right", padx=(10, 0))

        ctk.CTkCheckBox(
            form_frame,
            text="Afficher l'image sur presque toute la surface du bouton",
            variable=image_full_var,
            onvalue=True,
            offvalue=False
        ).pack(fill="x", padx=35, pady=(0, 8))

        # Settings of the "Knob" and "Slider" types (shown by apply_type according to the chosen type)
        knob_labels = dict(knob_logic.KNOB_MODES)
        knob_mode_var = tk.StringVar(value=knob_labels.get(data.get("knob_mode", "volume"), knob_labels["volume"]))
        knob_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        ctk.CTkLabel(
            knob_frame, anchor="w", justify="left", wraplength=560, text_color=T("#9CA3AF", "text"),
            text="Bouton rond qui tourne avec la molette de la souris. Un clic lance la séquence ci-dessous (facultatif)."
        ).pack(fill="x", pady=(0, 6))
        knob_row = ctk.CTkFrame(knob_frame, fg_color="transparent")
        knob_row.pack(fill="x")
        ctk.CTkOptionMenu(
            knob_row, values=list(knob_labels.values()), variable=knob_mode_var, width=330
        ).pack(side="left")
        ctk.CTkLabel(knob_row, text="Pas :", text_color=T("#D1D5DB", "text")).pack(side="left", padx=(12, 4))
        knob_step_entry = ctk.CTkEntry(knob_row, width=60, placeholder_text="auto")
        knob_step_entry.pack(side="left")
        if data.get("knob_step"):
            knob_step_entry.insert(0, str(data.get("knob_step")))

        slider_labels = dict(knob_logic.SLIDER_MODES)
        slider_mode_var = tk.StringVar(
            value=slider_labels.get(data.get("knob_mode", "volume"), slider_labels["volume"])
        )
        slider_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        ctk.CTkLabel(
            slider_frame, anchor="w", justify="left", wraplength=560, text_color=T("#9CA3AF", "text"),
            text="Curseur de 0 à 100 % : glisse pour régler. Pas de séquence ni de clic."
        ).pack(fill="x", pady=(0, 6))
        ctk.CTkOptionMenu(
            slider_frame, values=list(slider_labels.values()), variable=slider_mode_var, width=330
        ).pack(anchor="w")
        ctk.CTkFrame(form_frame, height=7, fg_color="transparent").pack()

        def update_preview(*_args):
            try:
                size_value = int(text_size_entry.get())
            except ValueError:
                size_value = 14
            folder_now = type_var.get() == folder_label
            preview_data = {
                "name": name_entry.get().strip() or ("Nom du dossier" if folder_now else "Nom du bouton"),
                "hotkey": "" if folder_now else hotkey_var.get(),
                "folder": folder_now,
                "children": (existing or {}).get("children", {}) if is_folder(existing) else {},
                "color": color_var.get(),
                "text_size": size_value,
                "text_auto": text_auto_var.get(),
                "image": image_var.get(),
                "image_full": image_full_var.get()
            }
            knob_now = type_var.get() == knob_label
            slider_now = type_var.get() == slider_label
            if extra_preview["widget"] is not None:
                extra_preview["widget"].destroy()
                extra_preview["widget"] = None
            if knob_now or slider_now:  # same rendering as on the grid
                preview_button.pack_forget()
                if knob_now:
                    mode_key = next((m for m, lab in knob_labels.items() if lab == knob_mode_var.get()), "volume")
                    try:
                        step_value = knob_logic.parse_step(knob_step_entry.get(), mode_key)
                    except ValueError:
                        step_value = knob_logic.KNOB_DEFAULT_STEP.get(mode_key, 1)
                    widget = KnobCanvas(
                        preview_slot, min(preview_width, preview_height) + (20 if not self.compact else 0),
                        color=color_var.get(), name=preview_data["name"], mode=mode_key, step=step_value,
                        value=65 if mode_key in MODE_VALUE else None, bg=resolve_bg(preview_holder),
                        text_color=text_color_var.get(), text_size=knob_logic.manual_text_size(preview_data)
                    )
                else:
                    mode_key = next((m for m, lab in slider_labels.items() if lab == slider_mode_var.get()), "volume")
                    widget = SliderCard(
                        preview_slot, max(preview_width, 200 if not self.compact else 150), preview_height,
                        color=color_var.get(), name=preview_data["name"], mode=mode_key,
                        text_color=text_color_var.get(), text_size=knob_logic.manual_text_size(preview_data)
                    )
                    widget.set_value(65)
                widget.pack()
                extra_preview["widget"] = widget
                return
            if not preview_button.winfo_ismapped():
                preview_button.pack()
            image, text_size, text = self.build_button_face(
                preview_data, preview_width, preview_height
            )
            try:
                preview_button.configure(
                    text=text,
                    image=image,
                    compound="top",
                    font=self._ctk_font(text_size),
                    fg_color=color_var.get(),
                    hover_color=color_var.get(),
                    text_color=text_color_var.get(),
                    corner_radius=6 if folder_now else 14,
                    border_width=4 if folder_now else 0,
                    border_color=blend_app_colors(color_var.get(), "#FFFFFF", 0.6)
                )
                preview_button._preview_image = image
            except Exception:
                pass

        name_entry.bind("<KeyRelease>", update_preview, add="+")
        text_size_entry.bind("<KeyRelease>", update_preview, add="+")
        for variable in (color_var, text_color_var, hotkey_var, text_auto_var,
                         image_var, image_full_var):
            variable.trace_add("write", update_preview)
        type_var.trace_add("write", apply_type)
        for variable in (knob_mode_var, slider_mode_var):
            variable.trace_add("write", update_preview)
        knob_step_entry.bind("<KeyRelease>", update_preview, add="+")
        update_text_size_state()
        apply_type()
        update_preview()

        # Final buttons
        buttons_frame = ctk.CTkFrame(
            editor,
            fg_color="transparent"
        )
        buttons_frame.pack(
            side="bottom",
            fill="x",
            padx=35,
            pady=25
        )

        def save_button():

            button_name = name_entry.get().strip()
            folder_now = type_var.get() == folder_label

            if not button_name:
                messagebox.showwarning(
                    "Nom manquant",
                    "Donne un nom à ton dossier." if folder_now else "Donne un nom à ton bouton.",
                    parent=editor
                )
                return

            text_size = editor_text_size(text_size_entry.get(), text_auto_var.get())
            if text_size is None:
                messagebox.showwarning(
                    "Taille invalide",
                    "La taille du texte doit être un nombre entre 8 et 48.",
                    parent=editor
                )
                return

            steps = []
            new_hotkey = ""
            if not folder_now:
                steps, delay_error = step_list.collect()
                if delay_error:
                    messagebox.showwarning("Délai invalide", delay_error, parent=editor)
                    return
                if not steps:
                    messagebox.showwarning(
                        "Séquence vide",
                        "Ajoute au moins une étape au bouton avant de l'enregistrer.",
                        parent=editor
                    )
                    return

                problems = [] if (type_var.get() == slider_label) else step_list.problems()  # a slider has no sequence
                if problems:
                    listing = "\n".join(
                        f"• Étape {number} : {message}" for number, message in problems[:6]
                    )
                    if not messagebox.askyesno(
                        "Étapes à vérifier",
                        f"{listing}\n\nCes étapes ne fonctionneront pas telles quelles. "
                        "Enregistrer quand même ?",
                        parent=editor
                    ):
                        return

                triggers_value, trigger_error = trigger_list.collect()
                if trigger_error:
                    messagebox.showwarning("Déclencheur invalide", trigger_error, parent=editor)
                    return

                new_hotkey = self.normalize_saved_hotkey(hotkey_var.get())
                if new_hotkey:
                    conflicts = hotkey_conflict_names(
                        self.config_data["buttons"],
                        edit_path,
                        index,
                        new_hotkey,
                        self.normalize_saved_hotkey,
                        lambda other, current: hotkeys.conflicts(
                            other, current, self.keyboard_layout()
                        ),
                    )
                    if conflicts and not messagebox.askyesno(
                        "Raccourci déjà utilisé",
                        f"« {new_hotkey} » est déjà attribué à : {', '.join(conflicts)}.\n\n"
                        "Les deux boutons se déclencheraient en même temps. Enregistrer quand même ?",
                        parent=editor
                    ):
                        return

            new_data = button_editor_common_data(
                button_name,
                description_entry.get(),
                color_var.get(),
                text_color_var.get(),
                text_size,
                text_auto_var.get(),
                image_var.get(),
                image_full_var.get(),
            )
            if (type_var.get() == slider_label) and not folder_now:
                slider_mode = next(
                    (mode for mode, label in slider_labels.items() if label == slider_mode_var.get()),
                    "volume",
                )
                new_data = apply_editor_control_type(new_data, "slider", slider_mode, "", "")
            elif (type_var.get() == knob_label) and not folder_now:
                knob_mode = next(
                    (mode for mode, label in knob_labels.items() if label == knob_mode_var.get()), "volume"
                )
                knob_step = knob_step_entry.get().strip()
                knob_data = {"knob": True, "knob_mode": knob_mode, "knob_step": knob_step}
                knob_error = knob_logic.validate_knob(knob_data)
                if knob_error:
                    messagebox.showwarning("Molette invalide", f"{knob_error[0].upper()}{knob_error[1:]}.", parent=editor)
                    return
                new_data = apply_editor_control_type(new_data, "knob", "", knob_mode, knob_step)
            if folder_now:
                password_hash = hash_password(password_entry.get()) if password_entry.get() else None
                new_data = apply_editor_folder_action(
                    new_data,
                    True,
                    existing,
                    is_folder(existing),
                    password_hash,
                    locked_existing and not remove_password_var.get(),
                )
            else:
                new_data = apply_editor_action_data(
                    new_data,
                    steps,
                    new_hotkey,
                    triggers_value,
                )

            edit_buttons[str(index)] = new_data

            self.commit()

            self.unregister_all_hotkeys()
            self.refresh_grid()
            self.register_all_hotkeys()

            editor.destroy()

        ctk.CTkButton(
            buttons_frame,
            text="Annuler",
            height=40,
            fg_color=T("#374151"),
            hover_color=T("#4B5563"),
            command=editor.destroy
        ).pack(side="left", expand=True, padx=(0, 8))

        ctk.CTkButton(
            buttons_frame,
            text="Enregistrer",
            height=40,
            fg_color=T("#2563EB"),
            hover_color=T("#1D4ED8"),
            command=save_button
        ).pack(side="right", expand=True, padx=(8, 0))

    # --------------------------------------------------------
    # KEYBOARD SHORTCUTS
    # --------------------------------------------------------

    def register_all_hotkeys(self):

        # Emergency stop shortcut: active even if the other shortcuts are disabled
        stop_hotkey = self.normalize_saved_hotkey(
            self.config_data.get("stop_hotkey", "ctrl+alt+x")
        )
        if stop_hotkey:
            try:
                for form in hotkeys.variants(stop_hotkey, self.keyboard_layout()):
                    global_keyboard.add_hotkey(
                        form,
                        lambda: self.after(0, self.stop_macro)
                    )
                    self.registered_hotkeys.append(form)
            except Exception as error:
                self.log_execution(
                    f"Impossible d'enregistrer le raccourci d'arrêt « {stop_hotkey} » : {error}",
                    "error"
                )

        if not self.config_data.get("hotkeys_enabled", True):
            return

        failed = []

        # Shortcuts work everywhere, even for buttons stored in folders
        for path, index, hotkey in registerable_button_hotkeys(
            self.config_data["buttons"],
            self.total_slots(),
            self.normalize_saved_hotkey,
        ):
            try:

                # The callback runs in the thread of the "keyboard" library:
                # go back to the Tk thread before touching the interface.
                callback = lambda i=index, p=path: self._hotkey_fire(i, p)

                for form in hotkeys.variants(hotkey, self.keyboard_layout()):
                    global_keyboard.add_hotkey(
                        form,
                        callback
                    )
                    self.registered_hotkeys.append(form)

            except Exception as error:
                failed.append(hotkey)
                self.log_execution(
                    f"Impossible d'enregistrer le raccourci « {hotkey} » : {error}",
                    "error"
                )

        if failed:
            self.status_label.configure(
                text=f"● Raccourci(s) non enregistré(s) : {', '.join(failed)} (voir le journal)",
                text_color=T("#FBBF24", "text")
            )

    def unregister_all_hotkeys(self):

        for hotkey in self.registered_hotkeys:

            try:
                global_keyboard.remove_hotkey(hotkey)
            except Exception:
                pass

        self.registered_hotkeys.clear()

    # --------------------------------------------------------
    # SETTINGS
    # --------------------------------------------------------

    def switch_profile(self, name):
        if profile_switch_action(self.config_data, name) == "none":
            return
        if profile_is_dirty(self.config_data):
            choice = messagebox.askyesnocancel(
                "Modifications non sauvegardées",
                "Le profil actuel contient des modifications non sauvegardées.\n\n"
                "Oui : sauvegarder avant de changer.\n"
                "Non : abandonner ces modifications.\n"
                "Annuler : rester sur le profil actuel."
            )
            if choice is None:
                return
            save_current = choice
        else:
            save_current = False
        self.unregister_all_hotkeys()
        activate_profile(self.config_data, name, save_current=save_current)
        self.current_path = []
        self.unlocked_folders = set()
        save_config(self.config_data)
        self.reset_history()
        self.refresh_grid()
        self.register_all_hotkeys()
        self.status_label.configure(
            text=f"● Profil « {name} » chargé",
            text_color=T("#4ADE80", "text")
        )

    def open_profiles(self):
        open_profiles_window(self)

    def open_settings(self):
        open_settings_window(self)

    def resize_grid(self, rows, columns):
        """Changes the grid size without visually moving the buttons. Indexes are computed with the
        number of columns: without remapping, changing the columns shuffled the buttons, and
        shrinking the grid hid them while leaving their shortcuts active."""
        old_columns = self.config_data.get("columns", DEFAULT_COLUMNS)
        overflow = []
        # Work on a copy: if the user cancels, nothing has changed
        remapped = remap_tree(
            deepcopy(self.config_data["buttons"]), old_columns, rows, columns, overflow
        )

        if overflow and not messagebox.askyesno(
            "Boutons hors grille",
            f"{len(overflow)} bouton(s) ne rentrent plus dans la nouvelle grille.\n"
            "Ils seront placés dans les archives (restaurables).\n\nContinuer ?"
        ):
            return False

        archive = self.config_data.setdefault("archive", [])
        for old_index, old_path, data in overflow:
            archive.append({
                "original_index": old_index,
                "original_path": list(old_path),
                "data": data
            })
        self.config_data["buttons"] = remapped
        self.config_data["rows"] = rows
        self.config_data["columns"] = columns
        self.current_path = []  # back to home
        return True

    def set_hotkeys_enabled(self, enabled):
        self.config_data["hotkeys_enabled"] = bool(enabled)
        self.unregister_all_hotkeys()
        if enabled:
            self.register_all_hotkeys()
        save_config(self.config_data)

    # --------------------------------------------------------
    # TOOLTIP
    # --------------------------------------------------------

    def show_tooltip(self, text):

        if not text:
            return

        self.status_label.configure(
            text=f"● {text}",
            text_color=T("#60A5FA", "text")
        )

    def hide_tooltip(self):

        self.status_label.configure(
            text="● Système prêt",
            text_color=T("#4ADE80", "text")
        )

    def update_status(self):

        here = self.current_buttons()
        count = sum(1 for data in here.values() if not is_folder(data))
        folders = sum(1 for data in here.values() if is_folder(data))
        total = count_buttons(self.config_data["buttons"])
        try:
            profile_dirty = profile_is_dirty(self.config_data)
        except Exception:
            profile_dirty = False
        text = status_text(
            count,
            folders,
            bool(self.current_path),
            total,
            profile_dirty,
        )
        self.status_label.configure(text=text, text_color=T("#4ADE80", "text"))

    # --------------------------------------------------------
    # CLOSING
    # --------------------------------------------------------

    def on_close(self):

        try:
            i18n.save_missing(os.path.dirname(os.path.abspath(CONFIG_FILE)))
        except OSError:
            pass
        self.stop_event.set()
        if self.active_macro_thread and self.active_macro_thread.is_alive():
            self.active_macro_thread.join(timeout=1.5)
        release_held_mouse_buttons()
        for job in (self._resize_job, self._save_job):
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
        self.unregister_all_hotkeys()
        try:
            global_keyboard.unhook_all()
        except Exception:
            pass
        area = small_screen.work_area(self)
        self.config_data["window_position"] = [area[0] + 40, area[1] + 40]
        save_active_profile(self.config_data)
        save_config(self.config_data)
        self.destroy()
