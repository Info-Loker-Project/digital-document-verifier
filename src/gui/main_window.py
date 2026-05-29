"""Main window layout and components."""
import textwrap
import time
import customtkinter as ctk
from tkinter import filedialog
from PIL import Image, ImageDraw, ImageFont
FITZ_IMPORT_ERROR = None
try:
    import fitz  # type: ignore[import-not-found]
except Exception:
    try:
        import pymupdf as fitz  # type: ignore[import-not-found]
    except Exception:
        FITZ_IMPORT_ERROR = "Tidak bisa import fitz/pymupdf."
        try:
            import traceback
            FITZ_IMPORT_ERROR = traceback.format_exc(limit=1).strip()
        except Exception:
            pass
        fitz = None

from .theme import TACTICAL_COLORS, TACTICAL_FONTS
from ..modules.integration import ForensicOrchestrator
from ..utils.file_utils import is_pdf_file, get_filename



class MainWindow:
    """Main window controller."""
    
    def __init__(self, app):
        """Initialize main window.
        
        Args:
            app: Parent DigitalVerifierApp instance
        """
        self.app = app
        self.orchestrator = ForensicOrchestrator()
        
        # Runtime variables
        self.reg_file_path = None
        self.reg_calculated_hash = None
        self.ver_file_path = None
        self.current_ver_image = None
        self.current_ver_ela = None
        self.ver_showing_ela = False
        self.last_verification_results = None
        self.current_pdf_page_texts = []
        self.pdf_preview_images = []
        self.doc_analysis_window = None
        self.doc_analysis_summary_label = None
        self.doc_analysis_preview_frame = None
        self.doc_analysis_segment_info_label = None
        self.doc_analysis_segment_image_label = None
        self.doc_analysis_segment_nav_label = None
        self.doc_analysis_segment_prev_btn = None
        self.doc_analysis_segment_next_btn = None
        self.doc_analysis_segment_baseline_image_label = None
        self.doc_analysis_segment_manipulated_image_label = None
        self.doc_analysis_segment_baseline_image_cache = None
        self.doc_analysis_segment_manipulated_image_cache = None
        self.doc_analysis_page_segments = {}
        self.doc_analysis_current_page = None
        self.doc_analysis_current_segment_index = 0
        
        # Authentication state
        self.reg_authenticated = False
        self.kpi_loaded_docs_value = None
        self.kpi_authenticity_value = None
        self.kpi_manipulation_value = None
        self.kpi_risk_value = None
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup main UI components."""
        # Command header
        header_frame = ctk.CTkFrame(
            self.app,
            height=72,
            corner_radius=10,
            fg_color=TACTICAL_COLORS["bg_header"],
            border_width=1,
            border_color=TACTICAL_COLORS["border"],
        )
        header_frame.pack(side="top", fill="x", padx=14, pady=(14, 0))
        header_frame.pack_propagate(False)

        ctk.CTkLabel(
            header_frame,
            text="DIGITAL DOCUMENT VERIFIER",
            font=TACTICAL_FONTS["title"],
            text_color=TACTICAL_COLORS["text_header"],
        ).pack(anchor="w", padx=18, pady=(10, 0))

        ctk.CTkLabel(
            header_frame,
            text="OFFLINE FORENSIC ANALYSIS CORE READY",
            font=TACTICAL_FONTS["subtitle"],
            text_color=TACTICAL_COLORS["text_header_dim"],
        ).pack(anchor="w", padx=18, pady=(0, 8))

        header_strip = ctk.CTkFrame(
            self.app,
            height=3,
            corner_radius=0,
            fg_color=TACTICAL_COLORS["bg_header_strip"],
        )
        header_strip.pack(fill="x", padx=14, pady=(0, 10))

        # Tabview
        self.tabview = ctk.CTkTabview(
            self.app,
            width=1000,
            height=600,
            fg_color="transparent",
            border_width=1,
            border_color=TACTICAL_COLORS["border_soft"],
            segmented_button_fg_color=TACTICAL_COLORS["bg_tab"],
            segmented_button_selected_color=TACTICAL_COLORS["bg_tab_active"],
            segmented_button_selected_hover_color=TACTICAL_COLORS["bg_tab_active_hover"],
            segmented_button_unselected_color=TACTICAL_COLORS["bg_tab"],
            segmented_button_unselected_hover_color=TACTICAL_COLORS["bg_tab_hover"],
            text_color=TACTICAL_COLORS["text_primary"],
            anchor="nw",
        )
        self.tabview.pack(padx=14, pady=(0, 14), fill="both", expand=True)
        
        self.tab_reg = self.tabview.add("REGISTRASI DOKUMEN")
        self.tab_ver = self.tabview.add("VERIFIKASI DOKUMEN")
        # self.tab_manip = self.tabview.add("ANALISIS MANIPULASI")

        self.tab_ver.configure(fg_color="transparent")
        self.tab_reg.configure(fg_color="transparent")
        # self.tab_manip.configure(fg_color="transparent")
        
        self.setup_verification_tab()
        self.setup_registration_tab()
        # self.setup_manipulation_tab()

    def _create_tactical_card(self, parent, **kwargs):
        """Create a consistent tactical card frame."""
        options = {
            "fg_color": TACTICAL_COLORS["bg_card"],
            "corner_radius": 12,
            "border_width": 1,
            "border_color": TACTICAL_COLORS["border_soft"],
        }
        options.update(kwargs)
        return ctk.CTkFrame(parent, **options)

    def _create_ver_kpi_card(self, parent, title, value_text, accent_color):
        """Create one KPI card for verification dashboard."""
        card = self._create_tactical_card(parent, fg_color=TACTICAL_COLORS["bg_card_alt"])
        card.pack(side="left", fill="both", expand=True, padx=4)

        ctk.CTkLabel(
            card,
            text=title,
            font=("Arial", 11, "bold"),
            text_color=TACTICAL_COLORS["text_secondary"],
        ).pack(anchor="w", padx=12, pady=(8, 2))

        value = ctk.CTkLabel(
            card,
            text=value_text,
            font=("Arial Black", 20),
            text_color=accent_color,
        )
        value.pack(anchor="w", padx=12, pady=(0, 8))
        return value

    def _set_verification_kpi(self, docs=None, auth=None, manip=None, risks=None):
        """Update KPI text values in verification tab."""
        if docs is not None and self.kpi_loaded_docs_value is not None:
            self.kpi_loaded_docs_value.configure(text=str(docs))
        if auth is not None and self.kpi_authenticity_value is not None:
            self.kpi_authenticity_value.configure(text=str(auth))
        if manip is not None and self.kpi_manipulation_value is not None:
            self.kpi_manipulation_value.configure(text=str(manip))
        if risks is not None and self.kpi_risk_value is not None:
            self.kpi_risk_value.configure(text=str(risks))

    def _get_manipulation_status(self, manipulation_pct):
        """Map manipulation percentage to status label."""
        if manipulation_pct is None:
            return "N/A"

        try:
            pct = float(manipulation_pct)
        except (TypeError, ValueError):
            return "N/A"

        if pct <= 0:
            return "Asli"
        if pct < 30:
            return "Rendah"
        if pct < 70:
            return "Sedang"
        return "Tinggi"
    
    def setup_registration_tab(self):
        """Setup registration tab UI with authentication screen."""
        self.tab_reg.grid_columnconfigure(0, weight=1)
        self.tab_reg.grid_rowconfigure(0, weight=1)
        
        # ========== AUTH FRAME (Shown first) ==========
        self.frame_reg_auth = ctk.CTkFrame(self.tab_reg, fg_color="transparent")
        self.frame_reg_auth.grid(row=0, column=0, sticky="nsew")
        self.frame_reg_auth.grid_columnconfigure(0, weight=1)
        self.frame_reg_auth.grid_rowconfigure(0, weight=1)
        
        # Center container
        auth_container = self._create_tactical_card(
            self.frame_reg_auth,
            width=860,
            height=510,
            fg_color=TACTICAL_COLORS["bg_panel_overlay"],
            border_color=TACTICAL_COLORS["accent"],
            border_width=1,
            corner_radius=16,
        )
        auth_container.place(relx=0.5, rely=0.5, anchor="center")
        auth_container.pack_propagate(False)
        
        # Header
        auth_header = ctk.CTkFrame(
            auth_container,
            height=78,
            corner_radius=0,
            fg_color=TACTICAL_COLORS["bg_tab"],
        )
        auth_header.pack(fill="x", pady=(0, 0))
        auth_header.pack_propagate(False)
        
        ctk.CTkLabel(
            auth_header,
            text="SECURITY AUTHENTICATION",
            font=("Arial Black", 18),
            text_color=TACTICAL_COLORS["text_header"],
        ).pack(expand=True)
        
        # Content
        auth_content = ctk.CTkFrame(auth_container, fg_color="transparent")
        auth_content.pack(fill="both", expand=True, padx=40, pady=30)
        
        ctk.CTkLabel(
            auth_content,
            text="Area ini memerlukan autentikasi.",
            font=("Arial", 13),
            text_color=TACTICAL_COLORS["text_primary"],
        ).pack(pady=(0, 5))
        ctk.CTkLabel(
            auth_content,
            text="Masukkan password untuk mengakses fitur registrasi dokumen.",
            font=("Arial", 11),
            text_color=TACTICAL_COLORS["text_secondary"],
        ).pack(pady=(0, 25))
        
        # Password entry frame
        entry_frame = self._create_tactical_card(
            auth_content,
            fg_color=TACTICAL_COLORS["bg_surface"],
            border_color=TACTICAL_COLORS["border"],
            corner_radius=10,
        )
        entry_frame.pack(fill="x", pady=10)
        entry_frame.grid_columnconfigure(1, weight=1)
        
        key_tag = self._create_tactical_card(
            entry_frame,
            fg_color=TACTICAL_COLORS["bg_panel_overlay"],
            border_color=TACTICAL_COLORS["border_soft"],
            corner_radius=9,
            width=90,
            height=44,
        )
        key_tag.grid(row=0, column=0, padx=(12, 8), pady=10)
        key_tag.grid_propagate(False)
        ctk.CTkLabel(
            key_tag,
            text="KEY",
            font=("Arial", 12, "bold"),
            text_color=TACTICAL_COLORS["accent"],
        ).place(relx=0.5, rely=0.5, anchor="center")
        
        self.reg_password_entry = ctk.CTkEntry(
            entry_frame,
            placeholder_text="Masukkan password...",
            show="●",
            height=45,
            font=("Arial", 14),
            border_width=1,
            border_color=TACTICAL_COLORS["border_soft"],
            fg_color=TACTICAL_COLORS["bg_panel_overlay"],
            text_color=TACTICAL_COLORS["text_primary"],
        )
        self.reg_password_entry.grid(row=0, column=1, padx=(0, 8), pady=10, sticky="ew")
        
        # Toggle visibility button
        self.reg_show_password = ctk.BooleanVar(value=False)
        self.reg_toggle_btn = ctk.CTkButton(
            entry_frame,
            text="SHOW",
            width=90,
            height=45,
            fg_color=TACTICAL_COLORS["bg_tab"],
            hover_color=TACTICAL_COLORS["bg_tab_hover"],
            border_width=1,
            border_color=TACTICAL_COLORS["border_soft"],
            command=self.toggle_reg_password_visibility,
            font=("Arial", 11, "bold"),
        )
        self.reg_toggle_btn.grid(row=0, column=2, padx=(0, 12), pady=10)
        
        # Error message label (hidden initially)
        self.lbl_auth_error = ctk.CTkLabel(
            auth_content,
            text="",
            font=("Arial", 11),
            text_color=TACTICAL_COLORS["status_danger"],
        )
        self.lbl_auth_error.pack(pady=(5, 0))
        
        # Verify button
        self.btn_reg_verify = ctk.CTkButton(
            auth_content,
            text="VERIFIKASI DAN AKSES",
            height=50,
            width=280,
            font=("Arial Black", 14),
            fg_color=TACTICAL_COLORS["accent"],
            hover_color=TACTICAL_COLORS["accent_glow"],
            text_color=TACTICAL_COLORS["bg_root"],
            command=self.verify_registration_access,
        )
        self.btn_reg_verify.pack(pady=(25, 10))
        
        # Bind Enter key
        self.reg_password_entry.bind("<Return>", lambda e: self.verify_registration_access())
        
        # ========== REGISTRATION CONTENT FRAME (Hidden initially) ==========
        self.frame_reg_content = ctk.CTkFrame(self.tab_reg, fg_color="transparent")
        self.frame_reg_content.grid_columnconfigure(0, weight=1)
        
        # Authenticated header
        auth_status_frame = self._create_tactical_card(
            self.frame_reg_content,
            fg_color=TACTICAL_COLORS["bg_card_alt"],
            border_color=TACTICAL_COLORS["status_success"],
            height=44,
            corner_radius=10,
        )
        auth_status_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(10, 0))
        
        status_inner = ctk.CTkFrame(auth_status_frame, fg_color="transparent")
        status_inner.pack(fill="x", padx=10, pady=8)
        
        ctk.CTkLabel(
            status_inner,
            text="AUTHENTICATED",
            font=("Arial Black", 11),
            text_color=TACTICAL_COLORS["status_success"],
        ).pack(side="left")
        
        self.btn_reg_lock = ctk.CTkButton(
            status_inner,
            text="LOCK",
            width=100,
            height=28,
            fg_color=TACTICAL_COLORS["bg_tab"],
            hover_color=TACTICAL_COLORS["bg_tab_hover"],
            border_width=1,
            border_color=TACTICAL_COLORS["status_success"],
            font=("Arial", 10, "bold"),
            command=self.lock_registration,
        )
        self.btn_reg_lock.pack(side="right")
        
        # Info banner
        info_frame = self._create_tactical_card(
            self.frame_reg_content,
            fg_color=TACTICAL_COLORS["bg_tab"],
            border_color=TACTICAL_COLORS["accent"],
        )
        info_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        ctk.CTkLabel(
            info_frame,
            text="UNGGAH FILE ASLI / ORIGINAL KE DATABASE LOKAL.",
            font=("Arial", 12, "bold"),
            text_color=TACTICAL_COLORS["text_primary"],
        ).pack(pady=10)
        
        # Upload button
        self.btn_reg_upload = ctk.CTkButton(
            self.frame_reg_content,
            text="PILIH FILE ASLI",
            command=self.reg_select_file,
            height=40,
            font=("Arial", 14, "bold"),
            fg_color=TACTICAL_COLORS["accent"],
            hover_color=TACTICAL_COLORS["accent_glow"],
            text_color=TACTICAL_COLORS["bg_root"],
        )
        self.btn_reg_upload.grid(row=2, column=0, padx=20, pady=20)
        
        self.lbl_reg_filename = ctk.CTkLabel(
            self.frame_reg_content,
            text="Tidak ada file dipilih",
            font=("Arial", 12),
            text_color=TACTICAL_COLORS["text_secondary"],
        )
        self.lbl_reg_filename.grid(row=3, column=0)
        
        # Input frame
        self.frame_reg_input = self._create_tactical_card(
            self.frame_reg_content,
            fg_color=TACTICAL_COLORS["bg_card_alt"],
            border_color=TACTICAL_COLORS["border"],
        )
        self.frame_reg_input.grid(row=4, column=0, padx=20, pady=20)
        
        ctk.CTkLabel(
            self.frame_reg_input,
            text="Deskripsi/Catatan File:",
            anchor="w",
            text_color=TACTICAL_COLORS["text_primary"],
        ).pack(fill="x", padx=10, pady=5)
        self.entry_reg_desc = ctk.CTkEntry(
            self.frame_reg_input,
            width=440,
            placeholder_text="Contoh: Peta Operasi Wilayah A (Tgl 12/12)",
            fg_color=TACTICAL_COLORS["bg_panel_overlay"],
            border_color=TACTICAL_COLORS["border_soft"],
            text_color=TACTICAL_COLORS["text_primary"],
        )
        self.entry_reg_desc.pack(padx=10, pady=10)
        
        self.lbl_reg_hash_preview = ctk.CTkLabel(
            self.frame_reg_input,
            text="Hash: -",
            text_color=TACTICAL_COLORS["text_secondary"],
            font=("Consolas", 11),
        )
        self.lbl_reg_hash_preview.pack(pady=5)
        
        # Save button
        self.btn_reg_save = ctk.CTkButton(
            self.frame_reg_content,
            text="SIMPAN KE DATABASE",
            command=self.reg_save_action,
            state="disabled",
            fg_color=TACTICAL_COLORS["status_success"],
            hover_color=TACTICAL_COLORS["status_success_hover"],
            text_color=TACTICAL_COLORS["bg_root"],
            font=("Arial", 13, "bold"),
            width=220,
            height=42,
        )
        self.btn_reg_save.grid(row=5, column=0, pady=20)
    
    def toggle_reg_password_visibility(self):
        """Toggle password visibility in registration auth."""
        if self.reg_show_password.get():
            self.reg_password_entry.configure(show="●")
            self.reg_toggle_btn.configure(text="SHOW")
            self.reg_show_password.set(False)
        else:
            self.reg_password_entry.configure(show="")
            self.reg_toggle_btn.configure(text="HIDE")
            self.reg_show_password.set(True)
    
    def verify_registration_access(self):
        """Verify password and show registration content."""
        password = self.reg_password_entry.get()
        
        if not password:
            self.lbl_auth_error.configure(text="Password tidak boleh kosong.")
            return
        
        # Verify password
        if self.orchestrator.verify_baseline_password(password):
            self.reg_authenticated = True
            self.lbl_auth_error.configure(text="")
            self.reg_password_entry.delete(0, "end")
            
            # Hide auth frame, show content frame
            self.frame_reg_auth.grid_forget()
            self.frame_reg_content.grid(row=0, column=0, sticky="nsew")
        else:
            self.lbl_auth_error.configure(text="Password salah. Akses ditolak.")
            self.reg_password_entry.delete(0, "end")
            self.reg_password_entry.focus()
    
    def lock_registration(self):
        """Lock registration and show auth screen."""
        self.reg_authenticated = False
        self.frame_reg_content.grid_forget()
        self.frame_reg_auth.grid(row=0, column=0, sticky="nsew")
        self.reg_password_entry.focus()
    
    def setup_verification_tab(self):
        """Setup verification tab UI."""
        self.tab_ver.grid_columnconfigure(1, weight=1)
        self.tab_ver.grid_rowconfigure(0, weight=1)
        
        # Sidebar
        self.ver_sidebar = self._create_tactical_card(
            self.tab_ver,
            width=270,
            fg_color=TACTICAL_COLORS["bg_card_alt"],
            border_color=TACTICAL_COLORS["border"],
        )
        self.ver_sidebar.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        ctk.CTkLabel(
            self.ver_sidebar,
            text="INPUT DOKUMEN",
            font=("Arial", 14, "bold"),
            text_color=TACTICAL_COLORS["text_primary"],
        ).pack(pady=(14, 8))
        
        self.btn_ver_upload = ctk.CTkButton(
            self.ver_sidebar,
            text="BUKA DOKUMEN PDF",
            command=self.ver_select_file,
            fg_color=TACTICAL_COLORS["accent"],
            hover_color=TACTICAL_COLORS["accent_glow"],
            text_color=TACTICAL_COLORS["bg_root"],
            font=("Arial", 12, "bold"),
            height=38,
        )
        self.btn_ver_upload.pack(padx=20, pady=(0, 12))

        preview_card = self._create_tactical_card(
            self.ver_sidebar,
            fg_color=TACTICAL_COLORS["bg_surface"],
            border_color=TACTICAL_COLORS["border"],
        )
        preview_card.pack(padx=10, pady=(0, 18), fill="x")
        
        ctk.CTkLabel(
            preview_card,
            text="PREVIEW DOKUMEN",
            font=("Arial", 11, "bold"),
            text_color=TACTICAL_COLORS["text_secondary"],
        ).pack(anchor="w", padx=10, pady=(8, 4))

        self.ver_preview_label = ctk.CTkLabel(
            preview_card,
            text="[Preview Area]",
            width=220,
            height=220,
            fg_color=TACTICAL_COLORS["bg_panel_overlay"],
            text_color=TACTICAL_COLORS["text_secondary"],
            corner_radius=8,
        )
        self.ver_preview_label.pack(padx=10, pady=(0, 10))

        self.btn_ver_doc_analysis = ctk.CTkButton(
            self.ver_sidebar,
            text="Analisis Dokumen",
            command=self.open_document_analysis_window,
            fg_color=TACTICAL_COLORS["bg_tab"],
            hover_color=TACTICAL_COLORS["bg_tab_hover"],
            border_width=1,
            border_color=TACTICAL_COLORS["status_info"],
            state="disabled",
            font=("Arial", 12, "bold"),
        )
        self.btn_ver_doc_analysis.pack(padx=20, pady=(0, 10))
                
        
        # Main panel
        self.ver_main = self._create_tactical_card(
            self.tab_ver,
            fg_color=TACTICAL_COLORS["bg_card"],
            border_color=TACTICAL_COLORS["border"],
        )
        self.ver_main.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.ver_main.grid_columnconfigure(0, weight=1)
        self.ver_main.grid_rowconfigure(4, weight=1)

        # KPI row
        kpi_row = ctk.CTkFrame(self.ver_main, fg_color="transparent")
        kpi_row.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))

        self.kpi_loaded_docs_value = self._create_ver_kpi_card(
            kpi_row,
            "DOKUMEN",
            "0",
            TACTICAL_COLORS["accent"],
        )
        self.kpi_authenticity_value = self._create_ver_kpi_card(
            kpi_row,
            "AUTHENTICITY",
            "N/A",
            TACTICAL_COLORS["status_success"],
        )
        self.kpi_manipulation_value = self._create_ver_kpi_card(
            kpi_row,
            "MANIPULASI",
            "N/A",
            TACTICAL_COLORS["status_warning"],
        )
        self.kpi_risk_value = self._create_ver_kpi_card(
            kpi_row,
            "STATUS",
            "N/A",
            TACTICAL_COLORS["status_danger"],
        )
        
        # Verdict
        self.frame_verdict = self._create_tactical_card(
            self.ver_main,
            fg_color=TACTICAL_COLORS["bg_card_alt"],
            border_color=TACTICAL_COLORS["border_soft"],
        )
        self.frame_verdict.grid(row=1, column=0, sticky="ew", padx=10, pady=(6, 8))
        
        ctk.CTkLabel(
            self.frame_verdict,
            text="STATUS VERIFIKASI:",
            font=("Arial", 12, "bold"),
            text_color=TACTICAL_COLORS["text_secondary"],
        ).pack(anchor="w", padx=12, pady=(10, 2))
        self.lbl_verdict = ctk.CTkLabel(
            self.frame_verdict,
            text="MENUNGGU DOKUMEN...",
            font=("Arial Black", 24),
            text_color=TACTICAL_COLORS["text_secondary"],
        )
        self.lbl_verdict.pack(anchor="w", padx=12, pady=(0, 10))
        
        # Database info
        self.frame_db_info = self._create_tactical_card(
            self.ver_main,
            fg_color=TACTICAL_COLORS["bg_surface"],
            border_width=2,
            border_color=TACTICAL_COLORS["border"],
        )
        self.frame_db_info.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 10))
        ctk.CTkLabel(
            self.frame_db_info,
            text="PENCOCOKAN HASHING:",
            font=("Arial", 12, "bold"),
            text_color=TACTICAL_COLORS["text_primary"],
        ).pack(anchor="w", padx=10, pady=5)
        self.lbl_db_result = ctk.CTkLabel(
            self.frame_db_info,
            text="-",
            font=("Consolas", 12),
            justify="left",
            text_color=TACTICAL_COLORS["text_secondary"],
        )
        self.lbl_db_result.pack(anchor="w", padx=10, pady=5)
        
        # report
        ctk.CTkLabel(
            self.ver_main,
            text="HASIL ANALISIS FORENSIK:",
            font=("Arial", 12, "bold"),
            text_color=TACTICAL_COLORS["text_primary"],
        ).grid(row=3, column=0, sticky="w", padx=10)
        self.txt_ver_report = ctk.CTkTextbox(
            self.ver_main,
            height=300,
            font=("Consolas", 12),
            fg_color=TACTICAL_COLORS["bg_panel_overlay"],
            border_width=1,
            border_color=TACTICAL_COLORS["border_soft"],
            text_color=TACTICAL_COLORS["text_primary"],
        )
        self.txt_ver_report.grid(row=4, column=0, sticky="nsew", padx=10, pady=(6, 10))
        self._set_verification_kpi(docs="0", auth="N/A", manip="N/A", risks="N/A")
    
    # def setup_manipulation_tab(self):
    #     """Setup manipulation analysis tab."""
    #     self.tab_manip.grid_columnconfigure(0, weight=1)
    #     self.tab_manip.grid_columnconfigure(1, weight=1)
    #     self.tab_manip.grid_rowconfigure(1, weight=1)

    #     info_frame = self._create_tactical_card(
    #         self.tab_manip,
    #         fg_color=TACTICAL_COLORS["bg_tab"],
    #         border_color=TACTICAL_COLORS["accent"],
    #     )
    #     info_frame.grid(row=0, column=0, columnspan=2, padx=20, pady=10, sticky="ew")
    #     ctk.CTkLabel(
    #         info_frame,
    #         text="HASIL TAB INI DIISI OTOMATIS SETELAH PROSES VERIFIKASI DOKUMEN.",
    #         font=("Arial", 12, "bold"),
    #         text_color=TACTICAL_COLORS["text_primary"],
    #     ).pack(pady=10)

    #     # Left panel: manipulated page summary.
    #     page_frame = self._create_tactical_card(
    #         self.tab_manip,
    #         fg_color=TACTICAL_COLORS["bg_card_alt"],
    #         border_color=TACTICAL_COLORS["status_danger"],
    #     )
    #     page_frame.grid(row=1, column=0, sticky="nsew", padx=(20, 10), pady=(10, 20))
    #     page_frame.grid_columnconfigure(0, weight=1)
    #     page_frame.grid_rowconfigure(1, weight=1)

    #     ctk.CTkLabel(
    #         page_frame,
    #         text="MANIPULATED PAGE",
    #         font=("Arial Black", 14),
    #         text_color=TACTICAL_COLORS["status_danger"],
    #     ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 8))

    #     self.txt_manipulated_page = ctk.CTkTextbox(
    #         page_frame,
    #         font=("Consolas", 11),
    #         fg_color=TACTICAL_COLORS["bg_panel_overlay"],
    #         border_width=1,
    #         border_color=TACTICAL_COLORS["border_soft"],
    #         text_color=TACTICAL_COLORS["text_primary"],
    #     )
    #     self.txt_manipulated_page.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

    #     # Right panel: manipulated page interior (segment-level detail).
    #     interior_frame = self._create_tactical_card(
    #         self.tab_manip,
    #         fg_color=TACTICAL_COLORS["bg_card_alt"],
    #         border_color=TACTICAL_COLORS["status_warning"],
    #     )
    #     interior_frame.grid(row=1, column=1, sticky="nsew", padx=(10, 20), pady=(10, 20))
    #     interior_frame.grid_columnconfigure(0, weight=1)
    #     interior_frame.grid_rowconfigure(1, weight=1)

    #     ctk.CTkLabel(
    #         interior_frame,
    #         text="MANIPULATED PAGE INTERIOR",
    #         font=("Arial Black", 14),
    #         text_color=TACTICAL_COLORS["status_warning"],
    #     ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 8))

    #     self.txt_manipulated_interior = ctk.CTkTextbox(
    #         interior_frame,
    #         font=("Consolas", 11),
    #         fg_color=TACTICAL_COLORS["bg_panel_overlay"],
    #         border_width=1,
    #         border_color=TACTICAL_COLORS["border_soft"],
    #         text_color=TACTICAL_COLORS["text_primary"],
    #     )
    #     self.txt_manipulated_interior.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

    #     self.reset_manipulation_tab()

    def reg_select_file(self):
        path = filedialog.askopenfilename(
            title="Pilih Dokumen Asli (PDF)",
            filetypes=[("PDF Files", "*.pdf")],
        )
        if path:
            if not is_pdf_file(path):
                self.show_message("warning", "FORMAT TIDAK DIDUKUNG", "Input dokumen asli hanya menerima file PDF.")
                return

            self.reg_file_path = path
            filename = get_filename(path)
            self.lbl_reg_filename.configure(text=f"File Terpilih: {filename}")
            
            from ..utils.file_utils import calculate_sha256
            self.reg_calculated_hash = calculate_sha256(path)
            self.lbl_reg_hash_preview.configure(text=f"Hash: {self.reg_calculated_hash}")
            self.btn_reg_save.configure(state="normal")
    
    def reg_save_action(self):
        """Handle save action for registration (already authenticated)."""
        desc = self.entry_reg_desc.get()
        if not desc:
            self.show_message("warning", "INFORMASI TIDAK LENGKAP",
                            "Mohon isi deskripsi file terlebih dahulu.")
            return
        
        # Use authenticated method (no password needed, already verified)
        result = self.orchestrator.register_file(self.reg_file_path, desc)
        
        if not result["success"]:
            self.show_message("error", "REGISTRATION FILE GAGAL", result.get("error", "Unknown error"))
            return
        
        self.show_message("success", "BASELINE FILE TELAH DIDAFTARKAN",
                        "File berhasil disimpan ke database lokal.")
        
        # Reset form
        self.entry_reg_desc.delete(0, "end")
        self.btn_reg_save.configure(state="disabled")
        self.lbl_reg_filename.configure(text="Tidak ada file dipilih")
        self.lbl_reg_hash_preview.configure(text="Hash: -")

    def ver_select_file(self):
        """Handle file selection for verification."""
        path = filedialog.askopenfilename(
            title="Pilih Dokumen PDF",
            filetypes=[("PDF Files", "*.pdf")],
        )
        if path:
            self.ver_file_path = path
            self.ver_process_file()

    def ver_process_file(self):
        """Process and analyze verification file."""
        self.txt_ver_report.delete("1.0", "end")
        self.lbl_verdict.configure(
            text="MENGANALISIS...",
            text_color=TACTICAL_COLORS["status_warning"],
        )
        self._set_verification_kpi(docs="1", auth="...", manip="...", risks="N/A")
        self.app.update()

        # Analyze file
        start_time = time.time()
        results = self.orchestrator.analyze_file(self.ver_file_path)
        end_time = time.time()
        duration = end_time - start_time
        
        self.last_verification_results = results
        manipulation_value = None

        # Update preview (PDF-only workflow)
        if not is_pdf_file(self.ver_file_path):
            self.show_message("warning", "FORMAT TIDAK DIDUKUNG", "Saat ini hanya file PDF yang didukung.")
            self.lbl_verdict.configure(
                text="FORMAT TIDAK DIDUKUNG",
                text_color=TACTICAL_COLORS["status_warning"],
            )
            self._set_verification_kpi(docs="1", auth="N/A", manip="N/A", risks="N/A")
            return

        self.ver_preview_label.configure(
            image=None,
            text="Dokumen PDF",
            text_color=TACTICAL_COLORS["text_primary"],
        )
        self.btn_ver_doc_analysis.configure(state="normal")

        auth_kpi = "N/A"
        manip_kpi = "N/A"

        # Update database info
        content_analysis = results.get("content_analysis")
        if content_analysis and not content_analysis.get("error"):
            manipulation = float(content_analysis.get("manipulation_percentage", 100.0))
            authenticity = float(content_analysis.get("authenticity_percentage", 0.0))
            baseline_name = content_analysis.get("baseline_filename", "Unknown")
            manipulation_value = manipulation
            auth_kpi = f"{authenticity:.2f}%"
            manip_kpi = f"{manipulation:.2f}%"

            db_msg = (
                f"Baseline: {baseline_name}\n"
                f"Authenticity: {authenticity:.2f}%\n"
                f"Manipulation: {manipulation:.2f}%"
            )
            self.frame_db_info.configure(
                border_color=(
                    TACTICAL_COLORS["status_success"]
                    if manipulation <= 0
                    else TACTICAL_COLORS["status_danger"]
                )
            )
        elif content_analysis and content_analysis.get("error"):
            db_msg = (
                "Pencocokan konten PDF tidak tersedia.\n"
                f"Alasan: {content_analysis.get('error')}\n"
                "Silakan registrasikan dokumen baseline asli terlebih dahulu."
            )
            self.frame_db_info.configure(border_color=TACTICAL_COLORS["status_warning"])
        elif results["db_match"]:
            db_msg = (
                "Hash Sesuai! Ditemukan di Database.\n"
                f"File Asli: {results['db_match']['filename']}\n"
                f"Deskripsi: {results['db_match']['description']}\n"
                f"Terdaftar: {results['db_match']['registered_at']}"
            )
            auth_kpi = "100.00%"
            manip_kpi = "0.00%"
            manipulation_value = 0.0
            self.frame_db_info.configure(border_color=TACTICAL_COLORS["status_success"])
        else:
            db_msg = (
                "FILE TERMANIPULASI.\n"
                "File ini telah dimodifikasi dan hash dengan dokumen asli tidak cocok"
            )
            if results.get("verdict") == "MANIPULATED":
                auth_kpi = "0.00%"
                manip_kpi = "100.00%"
                manipulation_value = 100.0
            self.frame_db_info.configure(border_color=TACTICAL_COLORS["status_danger"])

        status_kpi = self._get_manipulation_status(manipulation_value)

        self._set_verification_kpi(
            docs="1",
            auth=auth_kpi,
            manip=manip_kpi,
            risks=status_kpi,
        )

        self.lbl_db_result.configure(text=db_msg)

        # Update verdict
        verdict_colors = {
            "AUTHENTIC": TACTICAL_COLORS["status_success"],
            "MANIPULATED": TACTICAL_COLORS["status_danger"],
        }

        verdict_text = {
            "AUTHENTIC": "AUTHENTIC (VERIFIED)",
            "MANIPULATED": "MANIPULATED (FORENSIC FAIL)",
        }

        verdict_label = verdict_text.get(results["verdict"], "MANIPULATED")
        if results["verdict"] == "MANIPULATED" and content_analysis and not content_analysis.get("error"):
            verdict_label = (
                "MANIPULATED (FORENSIC FAIL) "
                f"[{content_analysis.get('manipulation_percentage', 0.0):.2f}%]"
            )
        elif results["verdict"] == "MANIPULATED":
            verdict_label = "MANIPULATED (FORENSIC FAIL) [N/A]"
        elif results["verdict"] == "AUTHENTIC" and content_analysis and not content_analysis.get("error"):
            verdict_label = (
                "AUTHENTIC (VERIFIED) "
                f"[{content_analysis.get('authenticity_percentage', 100.0):.2f}%]"
            )

        self.lbl_verdict.configure(
            text=verdict_label,
            text_color=verdict_colors.get(results["verdict"], TACTICAL_COLORS["status_danger"]),
        )

        # Generate report
        report = f"SHA-256: {results['hash']}\n"
        report += f"Total Waktu Deteksi: {duration:.2f} detik\n\n"

        if content_analysis and not content_analysis.get("error"):
            report += "[INTEGRITAS KONTEN PDF]\n"
            report += f"Baseline: {content_analysis.get('baseline_filename', 'Unknown')}\n"
            report += f"Skor Keaslian: {content_analysis.get('authenticity_percentage', 0.0):.2f}%\n"
            
            manip_doc_pct = float(content_analysis.get('manipulation_percentage', 0.0))
            report += f"Skor Manipulasi: {manip_doc_pct:.2f}%\n"
            
            if manip_doc_pct == 0:
                category = "Aman / Tidak Terdeteksi"
            elif manip_doc_pct <= 30:
                category = "Rendah"
            elif manip_doc_pct <= 60:
                category = "Sedang"
            else:
                category = "Tinggi"
            
            report += f"Kategori Manipulasi: {category}\n"
            
            page_items = content_analysis.get("page_integrity", [])
            total_pages = len(page_items)
            modified_pages = len([p for p in page_items if float(p.get("manipulation_percentage", 0.0)) > 0])
            
            report += f"Total Halaman: {total_pages}\n"
            report += f"Halaman Dimodifikasi: {modified_pages}\n\n"

            if page_items:
                report += "[STATUS PER HALAMAN]\n"
                for item in page_items:
                    manip_pct = float(item.get("manipulation_percentage", 0.0))
                    page_no = item.get("page_no", "?")
                    status = "ASLI"
                    
                    # Count how many segments on this page are modified
                    page_segments = [s for s in content_analysis.get("manipulated_sections", []) 
                                   if s.get("page_no") == page_no]
                    
                    if manip_pct > 0:
                        status = f"TERMANIPULASI ({len(page_segments)} bagian)"
                    
                    report += f"- Halaman {page_no}: {status}\n"
                report += "\n"
            
            report += "INFO: Detail segmen termanipulasi dapat dilihat pada tombol 'Analisis Dokumen'.\n\n"
        elif content_analysis and content_analysis.get("error"):
            report += "[PDF CONTENT-BASED INTEGRITY]\n"
            report += f"Error: {content_analysis.get('error')}\n"
            report += "Persentase manipulasi belum bisa dihitung tanpa baseline PDF asli.\n\n"

        report += f"[METADATA ANALYSIS]\n{results['metadata']}\n"

        if results["risk_flags"]:
            report += "\n[RISK FACTORS DETECTED]\n"
            report += "\n".join([f"❌ {r}" for r in results["risk_flags"]])

        if results["filename_analysis"]:
            report += "\n\n[FILENAME ANALYSIS]\n"
            report += "\n".join([f"ℹ️ {obs}" for obs in results["filename_analysis"]])

        self.txt_ver_report.configure(state="normal")
        self.txt_ver_report.delete("1.0", "end")
        self.txt_ver_report.insert("1.0", report)
        self.app.update_idletasks()

        self.refresh_document_analysis_window()

    def _clear_doc_analysis_preview(self):
        """Clear all thumbnail widgets from document analysis preview."""
        if not self.doc_analysis_preview_frame:
            return
        for child in self.doc_analysis_preview_frame.winfo_children():
            child.destroy()
        self.pdf_preview_images = []

    def _scroll_doc_preview(self, direction):
        """Scroll document preview list by one unit."""
        if not self.doc_analysis_preview_frame:
            return
        canvas = getattr(self.doc_analysis_preview_frame, "_parent_canvas", None)
        if canvas is not None:
            canvas.yview_scroll(direction, "units")

    def _bind_doc_preview_mousewheel(self, widget):
        """Bind mouse-wheel events so left preview list is always scrollable."""
        if not widget:
            return

        widget.bind("<MouseWheel>", lambda e: self._scroll_doc_preview(-1 if e.delta > 0 else 1), add="+")
        widget.bind("<Button-4>", lambda e: self._scroll_doc_preview(-1), add="+")
        widget.bind("<Button-5>", lambda e: self._scroll_doc_preview(1), add="+")

    def _build_page_status_map(self, content_analysis):
        """Map PDF page number to analysis status and percentages."""
        status_map = {}
        if content_analysis and not content_analysis.get("error"):
            for item in content_analysis.get("page_integrity", []):
                page_no = item.get("page_no")
                manipulation_pct = float(item.get("manipulation_percentage", 0.0))
                authenticity_pct = float(item.get("authenticity_percentage", 0.0))
                status_map[page_no] = {
                    "status": "MANIPULATED" if manipulation_pct > 0 else "AUTHENTIC",
                    "manipulation_percentage": manipulation_pct,
                    "authenticity_percentage": authenticity_pct,
                }
        return status_map

    def _apply_pdf_status_label(self, image, label_text, fill_color):
        """Draw a visible status label on a rendered PDF preview image."""
        if not label_text:
            return image

        draw = ImageDraw.Draw(image)
        font = ImageFont.load_default()
        padding_x = 10
        padding_y = 6
        text_bbox = draw.textbbox((0, 0), label_text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]

        box_left = 10
        box_top = 10
        box_right = box_left + text_width + (padding_x * 2)
        box_bottom = box_top + text_height + (padding_y * 2)

        draw.rectangle((box_left, box_top, box_right, box_bottom), fill=fill_color, outline=(255, 255, 255))
        draw.text((box_left + padding_x, box_top + padding_y), label_text, fill=(255, 255, 255), font=font)
        return image

    def _render_pdf_page_image(self, page, status, page_no=None):
        """Render one PDF page to PIL thumbnail and add status label and manipulation highlights."""
        if fitz is None:
            detail = FITZ_IMPORT_ERROR or "PyMuPDF tidak tersedia saat runtime EXE."
            raise RuntimeError(f"PyMuPDF tidak tersedia: {detail}")

        # Get all manipulated segments for this page if it's manipulated
        page_segments = []
        if status == "MANIPULATED" and page_no is not None:
            page_segments = self.doc_analysis_page_segments.get(page_no, [])

        if page_segments:
            # Use the robust multi-highlight renderer but for thumbnail size
            # We wrap the call to use the same logic
            segments_to_draw = [{**s, "_is_active": False} for s in page_segments]
            image, _ = self._render_highlighted_segments_page(page_no, segments_to_draw, is_thumbnail=True)
            if image:
                return image

        # Fallback to standard rendering if no segments or error
        matrix = fitz.Matrix(1.3, 1.3)
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        image.thumbnail((190, 250))

        marker_color = (
            TACTICAL_COLORS["status_danger"]
            if status == "MANIPULATED"
            else TACTICAL_COLORS["status_success"]
        )
        if status == "MANIPULATED":
            label_text = "DOKUMEN TIDAK ASLI"
        elif status == "AUTHENTIC":
            label_text = "DOKUMEN ASLI"
        else:
            label_text = "STATUS PDF"

        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, image.width - 1, image.height - 1), outline=marker_color, width=4)
        return self._apply_pdf_status_label(image, label_text, marker_color)

    def _create_pdf_thumbnail_card(self, parent, page_no, thumb_image, page_state):
        """Create card widget for each PDF page thumbnail."""
        card = self._create_tactical_card(
            parent,
            fg_color=TACTICAL_COLORS["bg_card_alt"],
            border_color=TACTICAL_COLORS["border_soft"],
            corner_radius=10,
        )
        card.pack(fill="x", padx=4, pady=6)

        ctk_thumb = ctk.CTkImage(thumb_image, size=(thumb_image.width, thumb_image.height))
        self.pdf_preview_images.append(ctk_thumb)

        img_label = ctk.CTkLabel(card, text="", image=ctk_thumb)
        img_label.pack(padx=8, pady=(8, 6))

        status = page_state.get("status", "UNKNOWN")
        display_status = "TERMANIPULASI" if status == "MANIPULATED" else "ASLI" if status == "AUTHENTIC" else "UNKNOWN"
        
        manip_pct = float(page_state.get("manipulation_percentage", 0.0))
        auth_pct = float(page_state.get("authenticity_percentage", 0.0))
        status_color = (
            TACTICAL_COLORS["status_danger"]
            if status == "MANIPULATED"
            else TACTICAL_COLORS["status_success"]
        )
        if status == "UNKNOWN":
            status_color = TACTICAL_COLORS["status_warning"]

        info_text = (
            f"Halaman {page_no} | {display_status}\n"
            f"Keaslian: {auth_pct:.2f}% | Manipulasi: {manip_pct:.2f}%"
        )
        ctk.CTkLabel(
            card,
            text=info_text,
            justify="left",
            text_color=status_color,
            font=("Consolas", 10),
        ).pack(anchor="w", padx=8, pady=(0, 8))

        page_segments = self.doc_analysis_page_segments.get(page_no, [])
        if status == "MANIPULATED" and page_segments:
            ctk.CTkButton(
                card,
                text="Lihat Segmen",
                width=100,
                height=28,
                fg_color=TACTICAL_COLORS["status_danger"],
                hover_color=TACTICAL_COLORS["status_danger_hover"],
                command=lambda p=page_no: self.open_page_segment_preview(p),
            ).pack(anchor="e", padx=8, pady=(0, 8))

            self._bind_doc_preview_mousewheel(card)

    def display_pdf_page_preview(self, pdf_path, content_analysis):
        """Show all PDF pages as image previews with manipulation marks."""
        if not self.doc_analysis_preview_frame:
            return

        self._clear_doc_analysis_preview()
        status_map = self._build_page_status_map(content_analysis)
        if fitz is None:
            ctk.CTkLabel(
                self.doc_analysis_preview_frame,
                text=(
                    "Preview gambar PDF memerlukan PyMuPDF, tetapi modul tidak bisa diload.\n"
                    f"Detail: {FITZ_IMPORT_ERROR or 'unknown error'}"
                ),
                text_color=TACTICAL_COLORS["status_warning"],
                justify="left",
                wraplength=190,
            ).pack(anchor="w", padx=6, pady=6)
            return

        try:
            doc = fitz.open(pdf_path)
        except Exception as e:
            ctk.CTkLabel(
                self.doc_analysis_preview_frame,
                text=f"Gagal membuka preview PDF: {e}",
                text_color=TACTICAL_COLORS["status_danger"],
                justify="left",
                wraplength=190,
            ).pack(anchor="w", padx=6, pady=6)
            return

        self.current_pdf_page_texts = []
        for idx, page in enumerate(doc, start=1):
            page_state = status_map.get(
                idx,
                {
                    "status": "UNKNOWN",
                    "manipulation_percentage": 0.0,
                    "authenticity_percentage": 0.0,
                },
            )
            thumb_image = self._render_pdf_page_image(page, page_state.get("status", "UNKNOWN"), page_no=idx)
            self._create_pdf_thumbnail_card(self.doc_analysis_preview_frame, idx, thumb_image, page_state)
            self.current_pdf_page_texts.append(
                {
                    "page_no": idx,
                    "status": page_state.get("status", "UNKNOWN"),
                }
            )

        doc.close()

    def open_document_analysis_window(self):
        """Open separate PDF analysis page/window."""
        if not self.last_verification_results or not self.ver_file_path:
            self.show_message(
                "warning",
                "ANALISIS BELUM TERSEDIA",
                "Lakukan verifikasi dokumen PDF terlebih dahulu.",
            )
            return

        if self.doc_analysis_window and self.doc_analysis_window.winfo_exists():
            self.doc_analysis_window.deiconify()
            self.doc_analysis_window.lift()
            self.doc_analysis_window.focus_force()
            self.refresh_document_analysis_window()
            return

        self.doc_analysis_window = ctk.CTkToplevel(self.app)
        self.doc_analysis_window.title("Analisis Dokumen PDF")
        self.doc_analysis_window.geometry("1080x760")
        self.doc_analysis_window.minsize(800, 600)
        self.doc_analysis_window.resizable(True, True)
        self.doc_analysis_window.attributes("-topmost", True)
        self.doc_analysis_window.configure(fg_color=TACTICAL_COLORS["bg_root"])

        root = self._create_tactical_card(
            self.doc_analysis_window,
            fg_color=TACTICAL_COLORS["bg_surface"],
            border_color=TACTICAL_COLORS["border"],
        )
        root.pack(fill="both", expand=True, padx=12, pady=12)
        root.grid_columnconfigure(0, weight=3)
        root.grid_columnconfigure(1, weight=2)
        root.grid_rowconfigure(1, weight=1)

        top_bar = self._create_tactical_card(
            root,
            fg_color=TACTICAL_COLORS["bg_tab"],
            border_color=TACTICAL_COLORS["accent"],
            corner_radius=10,
        )
        top_bar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        top_bar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            top_bar,
            text="ANALISIS DOKUMEN PDF",
            font=("Arial Black", 14),
            text_color=TACTICAL_COLORS["text_header"],
        ).grid(row=0, column=0, sticky="w", padx=12, pady=10)

        ctk.CTkButton(
            top_bar,
            text="Kembali",
            width=100,
            fg_color=TACTICAL_COLORS["bg_card_alt"],
            hover_color=TACTICAL_COLORS["bg_tab_hover"],
            border_width=1,
            border_color=TACTICAL_COLORS["border_soft"],
            command=self.doc_analysis_window.withdraw,
        ).grid(row=0, column=1, padx=(0, 10), pady=8)

        self.doc_analysis_summary_label = ctk.CTkLabel(
            root,
            text="Ringkasan belum tersedia.",
            justify="left",
            anchor="w",
            font=("Consolas", 11),
            text_color=TACTICAL_COLORS["text_secondary"],
        )
        self.doc_analysis_summary_label.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 8))

        self.doc_analysis_preview_frame = ctk.CTkScrollableFrame(
            root,
            fg_color=TACTICAL_COLORS["bg_card_alt"],
            corner_radius=10,
        )
        self.doc_analysis_preview_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        self._bind_doc_preview_mousewheel(self.doc_analysis_preview_frame)

        detail_frame = self._create_tactical_card(
            root,
            fg_color=TACTICAL_COLORS["bg_card_alt"],
            border_color=TACTICAL_COLORS["border_soft"],
        )
        detail_frame.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        detail_frame.grid_columnconfigure(0, weight=1)
        detail_frame.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            detail_frame,
            text="Preview Segment Termanipulasi",
            font=("Arial Black", 12),
            text_color=TACTICAL_COLORS["status_warning"],
        ).grid(row=0, column=0, sticky="w", padx=10, pady=(10, 6))

        nav_frame = ctk.CTkFrame(detail_frame, fg_color="transparent")
        nav_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))
        nav_frame.grid_columnconfigure(1, weight=1)

        self.doc_analysis_segment_prev_btn = ctk.CTkButton(
            nav_frame,
            text="◀",
            width=36,
            height=28,
            fg_color=TACTICAL_COLORS["bg_tab"],
            hover_color=TACTICAL_COLORS["bg_tab_hover"],
            border_width=1,
            border_color=TACTICAL_COLORS["border_soft"],
            state="disabled",
            command=self.show_prev_segment,
        )
        self.doc_analysis_segment_prev_btn.grid(row=0, column=0, padx=(0, 6))

        self.doc_analysis_segment_nav_label = ctk.CTkLabel(
            nav_frame,
            text="Belum ada segment dipilih",
            font=("Consolas", 10),
            justify="left",
            anchor="w",
            text_color=TACTICAL_COLORS["text_secondary"],
        )
        self.doc_analysis_segment_nav_label.grid(row=0, column=1, sticky="ew")

        # self.doc_analysis_segment_next_btn = ctk.CTkButton(
        #     nav_frame,
        #     text="▶",
        #     width=36,
        #     height=28,
        #     fg_color=TACTICAL_COLORS["bg_tab"],
        #     hover_color=TACTICAL_COLORS["bg_tab_hover"],
        #     border_width=1,
        #     border_color=TACTICAL_COLORS["border_soft"],
        #     state="disabled",
        #     command=self.show_next_segment,
        # )
        # self.doc_analysis_segment_next_btn.grid(row=0, column=2, padx=(6, 0))

        preview_content_frame = ctk.CTkFrame(detail_frame, fg_color="transparent")
        preview_content_frame.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        preview_content_frame.grid_columnconfigure(0, weight=65)
        preview_content_frame.grid_columnconfigure(1, weight=35)
        preview_content_frame.grid_rowconfigure(0, weight=1)

        compare_frame = ctk.CTkFrame(preview_content_frame, fg_color="transparent")
        compare_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        compare_frame.grid_columnconfigure(0, weight=1)
        compare_frame.grid_columnconfigure(1, weight=1)
        compare_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            compare_frame,
            text="Asli (Baseline)",
            font=("Arial", 11, "bold"),
            text_color=TACTICAL_COLORS["status_success"],
        ).grid(row=0, column=0, sticky="w", padx=(0, 6), pady=(0, 4))

        ctk.CTkLabel(
            compare_frame,
            text="Manipulated (Detected)",
            font=("Arial", 11, "bold"),
            text_color=TACTICAL_COLORS["status_danger"],
        ).grid(row=0, column=1, sticky="w", padx=(6, 0), pady=(0, 4))

        self.doc_analysis_segment_baseline_image_label = ctk.CTkLabel(
            compare_frame,
            text="Klik 'Lihat Segmen'\nuntuk menampilkan perbandingan.",
            fg_color=TACTICAL_COLORS["bg_panel_overlay"],
            text_color=TACTICAL_COLORS["text_secondary"],
            corner_radius=8,
            justify="center",
            wraplength=170,
        )
        self.doc_analysis_segment_baseline_image_label.grid(row=1, column=0, sticky="nsew", padx=(0, 6))

        self.doc_analysis_segment_manipulated_image_label = ctk.CTkLabel(
            compare_frame,
            text="Klik 'Lihat Segmen'\nuntuk menampilkan perbandingan.",
            fg_color=TACTICAL_COLORS["bg_panel_overlay"],
            text_color=TACTICAL_COLORS["text_secondary"],
            corner_radius=8,
            justify="center",
            wraplength=170,
        )
        self.doc_analysis_segment_manipulated_image_label.grid(row=1, column=1, sticky="nsew", padx=(6, 0))

        info_panel = self._create_tactical_card(
            preview_content_frame,
            fg_color=TACTICAL_COLORS["bg_surface"],
            border_color=TACTICAL_COLORS["border_soft"],
        )
        info_panel.grid(row=0, column=1, sticky="nsew")
        info_panel.grid_columnconfigure(0, weight=1)
        info_panel.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            info_panel,
            text="Keterangan Segmen",
            font=("Arial Black", 11),
            text_color=TACTICAL_COLORS["status_info"],
        ).grid(row=0, column=0, sticky="w", padx=10, pady=(8, 4))

        info_container = ctk.CTkFrame(info_panel, fg_color="transparent")
        info_container.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        info_container.grid_columnconfigure(0, weight=1)
        info_container.grid_rowconfigure(0, weight=1)

        self.doc_analysis_segment_info_text = ctk.CTkTextbox(
            info_container,
            font=("Consolas", 12),
            fg_color=TACTICAL_COLORS["bg_panel_overlay"],
            text_color=TACTICAL_COLORS["text_secondary"],
            corner_radius=8,
            wrap="none"
        )
        self.doc_analysis_segment_info_text.grid(row=0, column=0, sticky="nsew")

        # Horizontal scrollbar for the info textbox
        self.doc_analysis_info_h_scroll = ctk.CTkScrollbar(
            info_container,
            orientation="horizontal",
            command=self.doc_analysis_segment_info_text.xview
        )
        self.doc_analysis_info_h_scroll.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        self.doc_analysis_segment_info_text.configure(xscrollcommand=self.doc_analysis_info_h_scroll.set)

        self.doc_analysis_window.protocol("WM_DELETE_WINDOW", self.doc_analysis_window.withdraw)
        self.refresh_document_analysis_window()

    def refresh_document_analysis_window(self):
        """Refresh content inside document analysis window when data changes."""
        if not self.doc_analysis_window or not self.doc_analysis_window.winfo_exists():
            return

        results = self.last_verification_results or {}
        content_analysis = results.get("content_analysis") or {}

        baseline_name = content_analysis.get("baseline_filename", "Unknown")
        auth_pct = float(content_analysis.get("authenticity_percentage", 0.0))
        manip_pct = float(content_analysis.get("manipulation_percentage", 0.0))
        
        page_items = content_analysis.get("page_integrity", [])
        total_pages = len(page_items)
        modified_pages = len([p for p in page_items if float(p.get("manipulation_percentage", 0.0)) > 0])

        summary_text = (
            f"Baseline: {baseline_name} | "
            f"Keaslian: {auth_pct:.2f}% | Manipulasi: {manip_pct:.2f}% | "
            f"Halaman: {modified_pages}/{total_pages} dimodifikasi"
        )

        if self.doc_analysis_summary_label:
            summary_color = (
                TACTICAL_COLORS["status_success"]
                if manip_pct <= 0
                else TACTICAL_COLORS["status_warning"]
            )
            self.doc_analysis_summary_label.configure(text=summary_text, text_color=summary_color)

        manipulated_sections = content_analysis.get("manipulated_sections", [])
        self.doc_analysis_page_segments = {}
        for section in manipulated_sections:
            page_no = section.get("page_no")
            if page_no is None:
                continue
            if section.get("segment_type") == "page":
                continue
            self.doc_analysis_page_segments.setdefault(page_no, []).append(section)

        if self.ver_file_path:
            self.display_pdf_page_preview(self.ver_file_path, content_analysis)

        if hasattr(self, "doc_analysis_segment_info_text") and self.doc_analysis_segment_info_text:
            self.doc_analysis_segment_info_text.configure(state="normal")
            self.doc_analysis_segment_info_text.delete("1.0", "end")
            if not self.doc_analysis_page_segments:
                self.doc_analysis_segment_info_text.insert(
                    "1.0",
                    (
                        "Status:\n"
                        "{Belum ada segmen termanipulasi untuk dipreview.}\n\n"
                        "Petunjuk:\n"
                        "{Silakan pilih halaman lain jika tersedia.}"
                    )
                )
            else:
                self.doc_analysis_segment_info_text.insert(
                    "1.0",
                    (
                        "Status:\n"
                        "Menunggu segmen dipilih.\n\n"
                        "Petunjuk:\n"
                        "Pilih halaman termanipulasi di panel kiri, lalu klik tombol 'Lihat Segmen'."
                    )
                )
            self.doc_analysis_segment_info_text.configure(state="disabled")

    def open_page_segment_preview(self, page_no):
        """Open per-segment highlight preview for selected manipulated page."""
        segments = self.doc_analysis_page_segments.get(page_no, [])
        if not segments:
            self.show_message("warning", "SEGMEN TIDAK DITEMUKAN", f"Tidak ada segmen termanipulasi di Halaman {page_no}.")
            return

        self.doc_analysis_current_page = page_no
        self.doc_analysis_current_segment_index = 0
        self.refresh_segment_preview()

    def show_prev_segment(self):
        """Show previous manipulated segment in current page."""
        if self.doc_analysis_current_page is None:
            return
        if self.doc_analysis_current_segment_index <= 0:
            return
        self.doc_analysis_current_segment_index -= 1
        self.refresh_segment_preview()

    def show_next_segment(self):
        """Show next manipulated segment in current page."""
        if self.doc_analysis_current_page is None:
            return
        segments = self.doc_analysis_page_segments.get(self.doc_analysis_current_page, [])
        if self.doc_analysis_current_segment_index >= len(segments) - 1:
            return
        self.doc_analysis_current_segment_index += 1
        self.refresh_segment_preview()

    def _render_highlighted_segments_page(self, page_no, segment_or_segments, is_thumbnail=False):
        """Render one PDF page with highlights. 
        Supports is_thumbnail=True for smaller previews (main panel)."""
        if fitz is None:
            return None, 0

        # Normalize to list
        if isinstance(segment_or_segments, dict):
            segments = [segment_or_segments]
        else:
            segments = segment_or_segments

        if not segments:
            return None, 0

        # Use first segment for path and metadata
        first_segment = segments[0]
        pdf_path = first_segment.get("_pdf_path")
        if not pdf_path:
            return None, 0

        total_rect_count = 0

        try:
            doc = fitz.open(pdf_path)
        except Exception:
            return None, 0

        try:
            page = doc[page_no - 1]
            
            # Use smaller matrix for thumbnails to save memory/time
            scale_factor = 1.3 if is_thumbnail else 1.6
            matrix = fitz.Matrix(scale_factor, scale_factor)
            
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            rgba_image = image.convert("RGBA")
            overlay = Image.new("RGBA", rgba_image.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            scale_x = image.width / max(float(page.rect.width), 1.0)
            scale_y = image.height / max(float(page.rect.height), 1.0)

            for i, segment in enumerate(segments):
                is_active = bool(segment.get("_is_active", False))
                # Active segment is bright yellow/orange, others are red
                outline_color = (255, 193, 7, 255) if is_active else (231, 76, 60, 255)
                fill_color = (255, 193, 7, 100) if is_active else (231, 76, 60, 60)
                border_width = 5 if is_active else 3
                if is_thumbnail: border_width = 3

                # Priority 1: Use direct bbox if available
                bbox = None
                if segment.get("_use_baseline_bbox"):
                    bbox = segment.get("baseline_bbox")
                else:
                    bbox = segment.get("bbox")

                drawn_this_segment = False
                if bbox and len(bbox) >= 4 and any(v != 0 for v in bbox):
                    # Normalize coordinates to ensure x1 >= x0 and y1 >= y0
                    x0, y0, x1, y1 = bbox
                    left = int(min(x0, x1) * scale_x)
                    top = int(min(y0, y1) * scale_y)
                    right = int(max(x0, x1) * scale_x)
                    bottom = int(max(y0, y1) * scale_y)
                    
                    draw.rectangle((left, top, right, bottom), outline=outline_color, width=border_width)
                    draw.rectangle((left, top, right, bottom), fill=fill_color)
                    total_rect_count += 1
                    drawn_this_segment = True
                
                if not drawn_this_segment:
                    # Priority 2: Use "Manip" text (text_after) as primary search query
                    # This ensures consistency with what is shown in the right panel
                    query = (segment.get("text_after") or segment.get("highlight_query") or "").strip()
                    
                    if query:
                        # Try exact match first (case-insensitive for better luck)
                        rects = page.search_for(query)
                        
                        # SLIDING WINDOW SEARCH: If exact fails, try overlapping chunks of words
                        if not rects:
                            words = query.split()
                            # Pass 1: Try 4-word windows
                            for window_size in [4, 3]:
                                if len(words) >= window_size:
                                    for j in range(len(words) - window_size + 1):
                                        sub_query = " ".join(words[j:j+window_size])
                                        if len(sub_query) < 6: continue
                                        sub_rects = page.search_for(sub_query)
                                        if sub_rects:
                                            rects.extend(sub_rects)
                                    if rects: break 
                            
                            # Pass 2: If still nothing, try single long words (Deep Forensic Search)
                            if not rects:
                                long_words = sorted([w for w in words if len(w) >= 5], key=len, reverse=True)
                                for word in long_words[:4]:
                                    sub_rects = page.search_for(word)
                                    if sub_rects:
                                        rects.extend(sub_rects)
                                        print(f"  [DEBUG] Seg {i+1}: Deep match found word '{word}'")

                        if rects:
                            # Deduplicate and merge overlapping rects for cleaner UI
                            unique_rects = []
                            for r in rects:
                                is_new = True
                                for u in unique_rects:
                                    # If rects overlap significantly, don't add as new
                                    if (abs(r.x0 - u.x0) < 10 and abs(r.y0 - u.y0) < 10) or (r.intersect(u).get_area() > 0):
                                        is_new = False
                                        break
                                if is_new:
                                    unique_rects.append(r)

                            for rect in unique_rects:
                                # Normalize coordinates from fitz
                                left = int(min(rect.x0, rect.x1) * scale_x)
                                top = int(min(rect.y0, rect.y1) * scale_y)
                                right = int(max(rect.x0, rect.x1) * scale_x)
                                bottom = int(max(rect.y0, rect.y1) * scale_y)
                                
                                draw.rectangle((left, top, right, bottom), outline=outline_color, width=border_width)
                                draw.rectangle((left, top, right, bottom), fill=fill_color)
                            total_rect_count += len(unique_rects)
                            drawn_this_segment = True
                    
                    if not drawn_this_segment and bool(segment.get("_mark_if_no_match", False)):
                        draw.rectangle((4, 4, image.width - 4, image.height - 4), outline=outline_color, width=6)

            image = Image.alpha_composite(rgba_image, overlay).convert("RGB")

            label_text = (first_segment.get("_watermark_label") or "").strip()
            
            # Special watermark for thumbnails if it's manipulated
            if is_thumbnail and not label_text:
                label_text = "DOKUMEN TIDAK ASLI"
                label_color = TACTICAL_COLORS["status_danger"]
            else:
                label_color = first_segment.get("_watermark_color", (39, 174, 96))

            if label_text:
                image = self._apply_pdf_status_label(image, label_text, label_color)

            if is_thumbnail:
                image.thumbnail((190, 250))
                # Add outer border for thumbnail
                draw = ImageDraw.Draw(image)
                marker_color = label_color if label_text else TACTICAL_COLORS["status_danger"]
                draw.rectangle((0, 0, image.width - 1, image.height - 1), outline=marker_color, width=4)
            else:
                image.thumbnail((390, 560))
                
            return image, total_rect_count
        finally:
            doc.close()

    def refresh_segment_preview(self):
        """Refresh right panel with current manipulated segment highlight."""
        page_no = self.doc_analysis_current_page
        if page_no is None:
            return

        segments = self.doc_analysis_page_segments.get(page_no, [])
        if not segments:
            return

        idx = max(0, min(self.doc_analysis_current_segment_index, len(segments) - 1))
        self.doc_analysis_current_segment_index = idx
        segment = segments[idx]

        results = self.last_verification_results or {}
        content_analysis = results.get("content_analysis") or {}
        baseline_path = (
            content_analysis.get("baseline_path")
            or content_analysis.get("baseline_original_path")
            or content_analysis.get("original_baseline_path")
        )

        # Build list of ALL segments for this page to highlight them simultaneously
        baseline_segments_to_draw = []
        manipulated_segments_to_draw = []
        
        for s in segments:
            is_active = (s == segment)
            
            # For baseline: use baseline_path and set flag to use baseline_bbox
            baseline_segments_to_draw.append({
                **s,
                "_is_active": is_active,
                "_pdf_path": baseline_path,
                "_use_baseline_bbox": True,
                "_mark_if_no_match": False,
                "_watermark_label": "DOKUMEN ASLI",
                "_watermark_color": TACTICAL_COLORS["status_success"],
            })
            
            # For manipulated: use current file path and use normal bbox
            manipulated_segments_to_draw.append({
                **s,
                "_is_active": is_active,
                "_pdf_path": self.ver_file_path,
                "_use_baseline_bbox": False,
                "_mark_if_no_match": False,
                "_watermark_label": "DOKUMEN TERUNGGAH",
                "_watermark_color": TACTICAL_COLORS["status_warning"],
            })

        # For baseline: provide path so it can be rendered, but ensure no markers are drawn
        clean_baseline_segment = {
            "_pdf_path": baseline_path,
            "highlight_query": "",
            "_mark_if_no_match": False,
            "_watermark_label": "DOKUMEN ASLI",
            "_watermark_color": TACTICAL_COLORS["status_success"],
        }
        baseline_image, _ = self._render_highlighted_segments_page(page_no, clean_baseline_segment, is_thumbnail=False)
        
        # For manipulated: show all markers with the current one active
        manipulated_image, rect_count = self._render_highlighted_segments_page(page_no, manipulated_segments_to_draw)

        if self.doc_analysis_segment_baseline_image_label:
            if baseline_image is not None:
                self.doc_analysis_segment_baseline_image_cache = ctk.CTkImage(
                    baseline_image,
                    size=(baseline_image.width, baseline_image.height),
                )
                self.doc_analysis_segment_baseline_image_label.configure(
                    image=self.doc_analysis_segment_baseline_image_cache,
                    text="",
                )
            else:
                self.doc_analysis_segment_baseline_image_label.configure(
                    image=None,
                    text="Preview baseline tidak tersedia.",
                )

        if self.doc_analysis_segment_manipulated_image_label:
            if manipulated_image is not None:
                self.doc_analysis_segment_manipulated_image_cache = ctk.CTkImage(
                    manipulated_image,
                    size=(manipulated_image.width, manipulated_image.height),
                )
                self.doc_analysis_segment_manipulated_image_label.configure(
                    image=self.doc_analysis_segment_manipulated_image_cache,
                    text="",
                )
            else:
                self.doc_analysis_segment_manipulated_image_label.configure(
                    image=None,
                    text="Preview manipulated tidak tersedia.",
                )

        if self.doc_analysis_segment_nav_label:
            self.doc_analysis_segment_nav_label.configure(
                text=f"Halaman {page_no} | Segmen {idx + 1}/{len(segments)}"
            )

        if self.doc_analysis_segment_prev_btn:
            self.doc_analysis_segment_prev_btn.configure(
                state="normal" if idx > 0 else "disabled"
            )
        if self.doc_analysis_segment_next_btn:
            self.doc_analysis_segment_next_btn.configure(
                state="normal" if idx < len(segments) - 1 else "disabled"
            )

        if hasattr(self, "doc_analysis_segment_info_text") and self.doc_analysis_segment_info_text:

            self.doc_analysis_segment_info_text.configure(state="normal")
            self.doc_analysis_segment_info_text.delete("1.0", "end")
            
            # Add a summary of ALL manipulated parts on this page
            all_page_segments = segments
            page_summary = "DAFTAR MANIPULASI HALAMAN INI:\n"
            for i, s in enumerate(all_page_segments, 1):
                marker = "▶ " if s == segment else "  "
                s_status = s.get("status", "modified")
                page_summary += f"{marker}{i}. {s.get('label')} [{s_status}]\n"
                
                t_before = (s.get('text_before') or "").strip()
                t_after = (s.get('text_after') or "").strip()
                
                if t_before:
                    page_summary += f"     Asli : {t_before}\n"
                if t_after:
                    page_summary += f"     Manip: {t_after}\n"
                page_summary += "\n"
            page_summary += "-" * 40 + "\n\n"
            
            full_info = page_summary
            
            info_color = TACTICAL_COLORS["status_warning"] if segment.get("status") == "diubah" else TACTICAL_COLORS["text_primary"]
            
            self.doc_analysis_segment_info_text.insert("1.0", full_info)
            self.doc_analysis_segment_info_text.configure(
                state="disabled",
                text_color=info_color
            )

    def _wrap_info_value(self, value, width=28):
        """Wrap long value text so it always fits inside the segment info panel."""
        text = str(value).strip() if value is not None else ""
        if not text:
            return "-"
        return textwrap.fill(
            text,
            width=width,
            break_long_words=False,
            break_on_hyphens=False,
        )

    def display_image_ver(self, pil_image):
        ratio = pil_image.width / pil_image.height
        w = 220
        h = int(w / ratio)

        ctk_img = ctk.CTkImage(pil_image, size=(w, h))
        self.ver_preview_label.configure(image=ctk_img, text="")


    def show_message(self, msg_type, title, message):
        """Show tactical message dialog."""
        dialog = ctk.CTkToplevel(self.app)
        dialog.title(title)
        dialog.geometry("520x320")
        dialog.resizable(False, False)
        dialog.transient(self.app)
        dialog.grab_set()
        dialog.configure(fg_color=TACTICAL_COLORS["bg_surface"])

        dialog.update_idletasks()
        width = dialog.winfo_width()
        height = dialog.winfo_height()
        x = (dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (dialog.winfo_screenheight() // 2) - (height // 2)
        dialog.geometry(f"{width}x{height}+{x}+{y}")

        styles = {
            "success": {
                "line": TACTICAL_COLORS["status_success"],
                "hover": TACTICAL_COLORS["status_success_hover"],
                "icon": "[ OK ]",
            },
            "error": {
                "line": TACTICAL_COLORS["status_danger"],
                "hover": TACTICAL_COLORS["status_danger_hover"],
                "icon": "[ !! ]",
            },
            "warning": {
                "line": TACTICAL_COLORS["status_warning"],
                "hover": TACTICAL_COLORS["status_warning_hover"],
                "icon": "[ .. ]",
            },
            "info": {
                "line": TACTICAL_COLORS["status_info"],
                "hover": TACTICAL_COLORS["status_info_hover"],
                "icon": "[ i ]",
            },
        }

        style = styles.get(msg_type, styles["info"])

        root_card = ctk.CTkFrame(
            dialog,
            corner_radius=16,
            fg_color=TACTICAL_COLORS["bg_card"],
            border_width=1,
            border_color=TACTICAL_COLORS["border"],
        )
        root_card.pack(fill="both", expand=True, padx=16, pady=16)

        top_bar = ctk.CTkFrame(
            root_card,
            fg_color=TACTICAL_COLORS["bg_panel_overlay"],
            corner_radius=12,
            border_width=1,
            border_color=style["line"],
        )
        top_bar.pack(fill="x", padx=14, pady=(14, 10), ipady=8)

        ctk.CTkLabel(
            top_bar,
            text=f"{style['icon']}    {title.upper()}",
            font=("Arial Black", 13),
            text_color=style["line"],
            anchor="w",
        ).pack(fill="x", padx=12, pady=6)

        body = ctk.CTkFrame(root_card, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        ctk.CTkLabel(
            body,
            text=message,
            font=("Arial", 12),
            text_color=TACTICAL_COLORS["text_secondary"],
            justify="left",
            wraplength=455,
            anchor="w",
        ).pack(fill="x", pady=(4, 10))

        ctk.CTkButton(
            body,
            text="DIMENGERTI",
            width=180,
            height=38,
            corner_radius=10,
            fg_color=style["line"],
            hover_color=style["hover"],
            font=("Arial", 11, "bold"),
            command=dialog.destroy,
        ).pack(anchor="e", pady=(4, 8))

        dialog.focus_force()
