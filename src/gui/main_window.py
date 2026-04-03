"""Main window layout and components."""
import customtkinter as ctk
from tkinter import filedialog
from PIL import Image, ImageDraw
import os
try:
    import fitz  # type: ignore[import-not-found]
except Exception:
    fitz = None

from ..modules.integration import ForensicOrchestrator
from ..utils.file_utils import is_image_file, get_filename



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
        
        # Authentication state
        self.reg_authenticated = False
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup main UI components."""
        # Header
        header_frame = ctk.CTkFrame(self.app, height=50, corner_radius=0, fg_color="#1a1a1a")
        header_frame.pack(side="top", fill="x")
        ctk.CTkLabel(header_frame, text="DIGITAL DOCUMENT VERIFIER",
                     font=("Arial Black", 20), text_color="#3498db").pack(pady=10)
        
        # Tabview
        self.tabview = ctk.CTkTabview(self.app, width=1000, height=600)
        self.tabview.pack(padx=20, pady=20, fill="both", expand=True)
        
        self.tab_reg = self.tabview.add("REGISTRASI DOKUMEN")
        self.tab_ver = self.tabview.add("VERIFIKASI DOKUMEN")
        self.tab_manip = self.tabview.add("ANALISIS MANIPULASI")
        
        self.setup_registration_tab()
        self.setup_verification_tab()
        self.setup_manipulation_tab()
    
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
        auth_container = ctk.CTkFrame(self.frame_reg_auth, fg_color="#1e1e1e", corner_radius=15)
        auth_container.place(relx=0.5, rely=0.5, anchor="center")
        
        # Header
        auth_header = ctk.CTkFrame(auth_container, height=80, corner_radius=0, fg_color="#2c3e50")
        auth_header.pack(fill="x", pady=(0, 0))
        auth_header.pack_propagate(False)
        
        ctk.CTkLabel(auth_header, text="🔒 SECURITY AUTHENTICATION",
                     font=("Arial Black", 18), text_color="#3498db").pack(expand=True)
        
        # Content
        auth_content = ctk.CTkFrame(auth_container, fg_color="transparent")
        auth_content.pack(fill="both", expand=True, padx=40, pady=30)
        
        ctk.CTkLabel(auth_content, text="Area ini memerlukan autentikasi.",
                     font=("Arial", 13), text_color="#bdc3c7").pack(pady=(0, 5))
        ctk.CTkLabel(auth_content, text="Masukkan password untuk mengakses fitur registrasi dokumen.",
                     font=("Arial", 11), text_color="#7f8c8d").pack(pady=(0, 25))
        
        # Password entry frame
        entry_frame = ctk.CTkFrame(auth_content, fg_color="#2c3e50", corner_radius=10)
        entry_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(entry_frame, text="🔑", font=("Arial", 24)).pack(side="left", padx=(15, 10))
        
        self.reg_password_entry = ctk.CTkEntry(entry_frame, placeholder_text="Enter password...",
                                               show="●", width=300, height=45, font=("Arial", 14),
                                               border_width=0, fg_color="transparent")
        self.reg_password_entry.pack(side="left", padx=(5, 10), fill="x", expand=True)
        
        # Toggle visibility button
        self.reg_show_password = ctk.BooleanVar(value=False)
        self.reg_toggle_btn = ctk.CTkButton(entry_frame, text="👁", width=45, height=45,
                                            fg_color="transparent", hover_color="#34495e",
                                            command=self.toggle_reg_password_visibility, 
                                            font=("Arial", 18))
        self.reg_toggle_btn.pack(side="right", padx=10)
        
        # Error message label (hidden initially)
        self.lbl_auth_error = ctk.CTkLabel(auth_content, text="", 
                                           font=("Arial", 11), text_color="#e74c3c")
        self.lbl_auth_error.pack(pady=(5, 0))
        
        # Verify button
        self.btn_reg_verify = ctk.CTkButton(auth_content, text="🔓 VERIFY & ACCESS",
                                            height=50, width=280,
                                            font=("Arial Black", 14),
                                            fg_color="#27ae60", hover_color="#2ecc71",
                                            command=self.verify_registration_access)
        self.btn_reg_verify.pack(pady=(25, 10))
        
        # Bind Enter key
        self.reg_password_entry.bind("<Return>", lambda e: self.verify_registration_access())
        
        # ========== REGISTRATION CONTENT FRAME (Hidden initially) ==========
        self.frame_reg_content = ctk.CTkFrame(self.tab_reg, fg_color="transparent")
        self.frame_reg_content.grid_columnconfigure(0, weight=1)
        
        # Authenticated header
        auth_status_frame = ctk.CTkFrame(self.frame_reg_content, fg_color="#27ae60", height=40)
        auth_status_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(10, 0))
        
        status_inner = ctk.CTkFrame(auth_status_frame, fg_color="transparent")
        status_inner.pack(fill="x", padx=10, pady=8)
        
        ctk.CTkLabel(status_inner, text="✓ AUTHENTICATED", 
                     font=("Arial Black", 11), text_color="white").pack(side="left")
        
        self.btn_reg_lock = ctk.CTkButton(status_inner, text="🔒 LOCK", 
                                          width=80, height=28,
                                          fg_color="#1e8449", hover_color="#145a32",
                                          font=("Arial", 10, "bold"),
                                          command=self.lock_registration)
        self.btn_reg_lock.pack(side="right")
        
        # Info banner
        info_frame = ctk.CTkFrame(self.frame_reg_content, fg_color="#2c3e50")
        info_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        ctk.CTkLabel(info_frame, text="UNGGAH FILE ASLI/ORIGINAL KE DATABASE LOKAL.",
                     font=("Arial", 12, "bold")).pack(pady=10)
        
        # Upload button
        self.btn_reg_upload = ctk.CTkButton(self.frame_reg_content, text="📂 PILIH FILE ASLI",
                                           command=self.reg_select_file, height=40, font=("Arial", 14))
        self.btn_reg_upload.grid(row=2, column=0, padx=20, pady=20)
        
        self.lbl_reg_filename = ctk.CTkLabel(self.frame_reg_content, text="Tidak ada file dipilih", font=("Arial", 12))
        self.lbl_reg_filename.grid(row=3, column=0)
        
        # Input frame
        self.frame_reg_input = ctk.CTkFrame(self.frame_reg_content)
        self.frame_reg_input.grid(row=4, column=0, padx=20, pady=20)
        
        ctk.CTkLabel(self.frame_reg_input, text="Deskripsi/Catatan File:", anchor="w").pack(fill="x", padx=10, pady=5)
        self.entry_reg_desc = ctk.CTkEntry(self.frame_reg_input, width=400,
                                          placeholder_text="Contoh: Peta Operasi Wilayah A (Tgl 12/12)")
        self.entry_reg_desc.pack(padx=10, pady=10)
        
        self.lbl_reg_hash_preview = ctk.CTkLabel(self.frame_reg_input, text="Hash: -", text_color="gray")
        self.lbl_reg_hash_preview.pack(pady=5)
        
        # Save button
        self.btn_reg_save = ctk.CTkButton(self.frame_reg_content, text="SIMPAN KE DATABASE",
                                         command=self.reg_save_action, state="disabled", fg_color="green")
        self.btn_reg_save.grid(row=5, column=0, pady=20)
    
    def toggle_reg_password_visibility(self):
        """Toggle password visibility in registration auth."""
        if self.reg_show_password.get():
            self.reg_password_entry.configure(show="●")
            self.reg_toggle_btn.configure(text="👁")
            self.reg_show_password.set(False)
        else:
            self.reg_password_entry.configure(show="")
            self.reg_toggle_btn.configure(text="👁‍🗨")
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
        self.ver_sidebar = ctk.CTkFrame(self.tab_ver, width=250)
        self.ver_sidebar.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        ctk.CTkLabel(self.ver_sidebar, text="INPUT DOKUMEN", font=("Arial", 14, "bold")).pack(pady=10)
        
        self.btn_ver_upload = ctk.CTkButton(self.ver_sidebar, text="📂 BUKA DOKUMEN",
                                           command=self.ver_select_file)
        self.btn_ver_upload.pack(padx=20, pady=10)
        
        self.ver_preview_label = ctk.CTkLabel(self.ver_sidebar, text="[Preview Area]",
                                             width=220, height=220, fg_color="black")
        self.ver_preview_label.pack(padx=10, pady=20)

        self.ver_pdf_preview = ctk.CTkScrollableFrame(self.ver_sidebar, width=220, height=260)
        self.ver_pdf_preview.pack(padx=10, pady=(0, 10), fill="both", expand=True)
        self.lbl_pdf_placeholder = ctk.CTkLabel(
            self.ver_pdf_preview,
            text="Preview halaman PDF akan muncul di sini.",
            justify="left",
            wraplength=190,
        )
        self.lbl_pdf_placeholder.pack(anchor="w", padx=6, pady=6)
        
        self.btn_ver_ela = ctk.CTkButton(self.ver_sidebar, text="ANALISIS VISUAL",
                                        command=self.toggle_ela_view, state="disabled", fg_color="gray")
        self.btn_ver_ela.pack(padx=20, pady=10)
        
        # Main panel
        self.ver_main = ctk.CTkFrame(self.tab_ver)
        self.ver_main.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.ver_main.grid_columnconfigure(0, weight=1)
        
        # Verdict
        self.frame_verdict = ctk.CTkFrame(self.ver_main, fg_color="transparent")
        self.frame_verdict.grid(row=0, column=0, sticky="ew", pady=10)
        
        ctk.CTkLabel(self.frame_verdict, text="STATUS VERIFIKASI:", font=("Arial", 12)).pack(anchor="w")
        self.lbl_verdict = ctk.CTkLabel(self.frame_verdict, text="MENUNGGU DOKUMEN...",
                                       font=("Arial Black", 24), text_color="gray")
        self.lbl_verdict.pack(anchor="w")
        
        # Database info
        self.frame_db_info = ctk.CTkFrame(self.ver_main, border_width=2, border_color="gray")
        self.frame_db_info.grid(row=1, column=0, sticky="ew", padx=10, pady=10)
        ctk.CTkLabel(self.frame_db_info, text="PENCOCOKAN HASHING:",
                 font=("Arial", 12, "bold")).pack(anchor="w", padx=10, pady=5)
        self.lbl_db_result = ctk.CTkLabel(self.frame_db_info, text="-",
                                     font=("Consolas", 12), justify="left")
        self.lbl_db_result.pack(anchor="w", padx=10, pady=5)
        
        # report
        ctk.CTkLabel(self.ver_main, text="Hasil Analisis Forensik:",
                 font=("Arial", 12, "bold")).grid(row=2, column=0, sticky="w", padx=10)
        self.txt_ver_report = ctk.CTkTextbox(self.ver_main, height=300, font=("Consolas", 12))
        self.txt_ver_report.grid(row=3, column=0, sticky="nsew", padx=10, pady=10)
    
    def setup_manipulation_tab(self):
        """Setup manipulation analysis tab."""
        self.tab_manip.grid_columnconfigure(0, weight=1)
        self.tab_manip.grid_columnconfigure(1, weight=1)
        self.tab_manip.grid_rowconfigure(1, weight=1)

        info_frame = ctk.CTkFrame(self.tab_manip, fg_color="#2c3e50")
        info_frame.grid(row=0, column=0, columnspan=2, padx=20, pady=10, sticky="ew")
        ctk.CTkLabel(
            info_frame,
            text="HASIL TAB INI DIISI OTOMATIS SETELAH PROSES VERIFIKASI DOKUMEN.",
            font=("Arial", 12, "bold"),
        ).pack(pady=10)

        # Left panel: manipulated page summary.
        page_frame = ctk.CTkFrame(self.tab_manip)
        page_frame.grid(row=1, column=0, sticky="nsew", padx=(20, 10), pady=(10, 20))
        page_frame.grid_columnconfigure(0, weight=1)
        page_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            page_frame,
            text="MANIPULATED PAGE",
            font=("Arial Black", 14),
            text_color="#e74c3c",
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 8))

        self.txt_manipulated_page = ctk.CTkTextbox(page_frame, font=("Consolas", 11))
        self.txt_manipulated_page.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        # Right panel: manipulated page interior (segment-level detail).
        interior_frame = ctk.CTkFrame(self.tab_manip)
        interior_frame.grid(row=1, column=1, sticky="nsew", padx=(10, 20), pady=(10, 20))
        interior_frame.grid_columnconfigure(0, weight=1)
        interior_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            interior_frame,
            text="MANIPULATED PAGE INTERIOR",
            font=("Arial Black", 14),
            text_color="#f39c12",
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 8))

        self.txt_manipulated_interior = ctk.CTkTextbox(interior_frame, font=("Consolas", 11))
        self.txt_manipulated_interior.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        self.reset_manipulation_tab()

    def reset_manipulation_tab(self):
        """Reset manipulation analysis fields to default text."""
        self.txt_manipulated_page.delete("1.0", "end")
        self.txt_manipulated_interior.delete("1.0", "end")
        self.txt_manipulated_page.insert(
            "1.0",
            "Belum ada data.\nLakukan verifikasi dokumen PDF untuk melihat halaman termanipulasi.",
        )
        self.txt_manipulated_interior.insert(
            "1.0",
            "Belum ada data.\nDetail interior halaman akan muncul setelah analisis konten PDF.",
        )

    def update_manipulation_tab(self, content_analysis):
        """Update manipulation analysis tab using content analysis result."""
        self.txt_manipulated_page.delete("1.0", "end")
        self.txt_manipulated_interior.delete("1.0", "end")

        if not content_analysis or content_analysis.get("error"):
            reason = "Tidak tersedia"
            if content_analysis and content_analysis.get("error"):
                reason = content_analysis.get("error")
            self.txt_manipulated_page.insert(
                "1.0",
                f"Data manipulated page tidak tersedia.\nAlasan: {reason}",
            )
            self.txt_manipulated_interior.insert(
                "1.0",
                f"Data manipulated page interior tidak tersedia.\nAlasan: {reason}",
            )
            return

        page_integrity = content_analysis.get("page_integrity", [])
        page_sections = [
            sec for sec in content_analysis.get("manipulated_sections", [])
            if sec.get("segment_type") == "page"
        ]
        interior_sections = [
            sec for sec in content_analysis.get("manipulated_sections", [])
            if sec.get("segment_type") != "page"
        ]

        if page_integrity:
            page_lines = []
            for item in page_integrity:
                page_no = item.get("page_no", "?")
                auth_pct = float(item.get("authenticity_percentage", 0.0))
                manip_pct = float(item.get("manipulation_percentage", 0.0))
                verdict = "MANIPULATED" if manip_pct > 0 else "AUTHENTIC"
                page_lines.append(
                    f"Page {page_no}: {verdict} | Authenticity {auth_pct:.2f}% | Manipulation {manip_pct:.2f}%"
                )
            self.txt_manipulated_page.insert("1.0", "\n".join(page_lines))
        elif page_sections:
            self.txt_manipulated_page.insert(
                "1.0",
                "\n".join(
                    [
                        f"Page {sec.get('page_no', '?')}: {sec.get('status', 'modified')} ({sec.get('explanation', 'page mismatch')})"
                        for sec in page_sections
                    ]
                ),
            )
        else:
            self.txt_manipulated_page.insert("1.0", "Tidak ditemukan manipulasi pada level halaman.")

        if interior_sections:
            interior_lines = []
            for sec in interior_sections:
                interior_lines.append(
                    f"Page {sec.get('page_no', '?')} | {sec.get('label', 'Unknown segment')} | "
                    f"type={sec.get('segment_type', 'unknown')} | status={sec.get('status', 'modified')} | "
                    f"{sec.get('explanation', 'Perubahan terdeteksi')}"
                )
            self.txt_manipulated_interior.insert("1.0", "\n".join(interior_lines))
        else:
            self.txt_manipulated_interior.insert(
                "1.0",
                "Tidak ada detail manipulasi interior halaman yang terdeteksi.",
            )

    def reg_select_file(self):
        path = filedialog.askopenfilename()
        if path:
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
            self.show_message("warning", "MISSING INFORMATION",
                            "Mohon isi deskripsi file terlebih dahulu.")
            return
        
        # Use authenticated method (no password needed, already verified)
        result = self.orchestrator.register_file(self.reg_file_path, desc)
        
        if not result["success"]:
            self.show_message("error", "REGISTRATION FAILED", result.get("error", "Unknown error"))
            return
        
        self.show_message("success", "BASELINE FILE REGISTERED",
                        "File berhasil disimpan ke database lokal.")
        
        # Reset form
        self.entry_reg_desc.delete(0, "end")
        self.btn_reg_save.configure(state="disabled")
        self.lbl_reg_filename.configure(text="Tidak ada file dipilih")
        self.lbl_reg_hash_preview.configure(text="Hash: -")

    def ver_select_file(self):
        """Handle file selection for verification."""
        path = filedialog.askopenfilename()
        if path:
            self.ver_file_path = path
            self.ver_process_file()

    def ver_process_file(self):
        """Process and analyze verification file."""
        self.txt_ver_report.delete("1.0", "end")
        self.lbl_verdict.configure(text="MENGANALISIS...", text_color="yellow")
        self.app.update()

        # Analyze file
        results = self.orchestrator.analyze_file(self.ver_file_path)
        self.last_verification_results = results

        # Update preview
        if is_image_file(self.ver_file_path):
            img = Image.open(self.ver_file_path)
            self.current_ver_image = img.copy()

            from ..modules.document_compare import CompareEngine
            self.current_ver_ela = CompareEngine.generate_ela(self.ver_file_path)

            self.display_image_ver(self.current_ver_image)
            self.update_pdf_preview(None, None)
            self.btn_ver_ela.configure(state="normal", fg_color="#c0392b")
        else:
            self.ver_preview_label.configure(image=None, text="Dokumen PDF/DOCX")
            self.display_pdf_page_preview(self.ver_file_path, content_analysis=results.get("content_analysis"))
            self.btn_ver_ela.configure(state="disabled", fg_color="gray")

        # Update database info
        content_analysis = results.get("content_analysis")
        if content_analysis and not content_analysis.get("error"):
            manipulation = float(content_analysis.get("manipulation_percentage", 100.0))
            authenticity = float(content_analysis.get("authenticity_percentage", 0.0))
            baseline_name = content_analysis.get("baseline_filename", "Unknown")

            db_msg = (
                "Pencocokan berbasis KONTEN PDF (bukan hash file).\n"
                f"Baseline: {baseline_name}\n"
                f"Authenticity: {authenticity:.2f}%\n"
                f"Manipulation: {manipulation:.2f}%"
            )
            self.frame_db_info.configure(border_color="#2ecc71" if manipulation <= 0 else "#e74c3c")
        elif content_analysis and content_analysis.get("error"):
            db_msg = (
                "Pencocokan konten PDF tidak tersedia.\n"
                f"Alasan: {content_analysis.get('error')}\n"
                "Silakan registrasikan dokumen baseline asli terlebih dahulu."
            )
            self.frame_db_info.configure(border_color="#f39c12")
        elif results["db_match"]:
            db_msg = (
                "Hash Sesuai! Ditemukan di Database.\n"
                f"File Asli: {results['db_match']['filename']}\n"
                f"Deskripsi: {results['db_match']['description']}\n"
                f"Terdaftar: {results['db_match']['registered_at']}"
            )
            self.frame_db_info.configure(border_color="#2ecc71")
        else:
            db_msg = (
                "FILE TERMANIPULASI.\n"
                "File ini telah dimodifikasi dan hash dengan dokumen asli tidak cocok"
            )
            self.frame_db_info.configure(border_color="#e74c3c")

        self.lbl_db_result.configure(text=db_msg)

        # Update verdict
        verdict_colors = {
            "AUTHENTIC": "#2ecc71",
            "MANIPULATED": "#e74c3c",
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
            text_color=verdict_colors.get(results["verdict"], "#e74c3c"),
        )

        # Generate report
        report = f"SHA-256: {results['hash']}\n\n"

        if content_analysis and not content_analysis.get("error"):
            report += "[PDF CONTENT-BASED INTEGRITY]\n"
            report += f"Baseline: {content_analysis.get('baseline_filename', 'Unknown')}\n"
            report += f"Authenticity Score: {content_analysis.get('authenticity_percentage', 0.0):.2f}%\n"
            report += f"Manipulation Score: {content_analysis.get('manipulation_percentage', 0.0):.2f}%\n"
            report += f"Total Segments: {content_analysis.get('total_segments', 0)}\n"
            report += f"Modified Segments: {content_analysis.get('modified_segments', 0)}\n\n"

            page_items = content_analysis.get("page_integrity", [])
            if page_items:
                report += "[PAGE INTEGRITY]\n"
                for item in page_items:
                    report += (
                        f"- Page {item.get('page_no', '?')}: "
                        f"{item.get('authenticity_percentage', 0.0):.2f}% authentic "
                        f"({item.get('manipulation_percentage', 0.0):.2f}% manipulated)\n"
                    )
                report += "\n"

            sections = content_analysis.get("manipulated_sections", [])
            if sections:
                report += "[MANIPULATED SECTIONS]\n"
                for idx, section in enumerate(sections[:10], 1):
                    report += (
                        f"{idx}. Page {section.get('page_no', '?')} -> "
                        f"{section.get('label', 'Unknown Segment')} "
                        f"[{section.get('status', 'modified')}]\n"
                    )
                if len(sections) > 10:
                    report += f"... dan {len(sections) - 10} section lainnya\n"
                report += "\n"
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

        self.txt_ver_report.insert("1.0", report)
        self.update_manipulation_tab(content_analysis)

    def update_pdf_preview(self, text_lines, status_color_map):
        """Reset PDF preview container for non-PDF files."""
        self.clear_pdf_preview()
        self.lbl_pdf_placeholder = ctk.CTkLabel(
            self.ver_pdf_preview,
            text="Preview halaman PDF akan muncul di sini.",
            justify="left",
            wraplength=190,
        )
        self.lbl_pdf_placeholder.pack(anchor="w", padx=6, pady=6)

    def clear_pdf_preview(self):
        """Clear all thumbnail widgets from PDF preview."""
        for child in self.ver_pdf_preview.winfo_children():
            child.destroy()
        self.pdf_preview_images = []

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

    def _render_pdf_page_image(self, page, status):
        """Render one PDF page to PIL thumbnail and add status mark."""
        if fitz is None:
            raise RuntimeError("PyMuPDF belum terpasang.")
        matrix = fitz.Matrix(1.3, 1.3)
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        image.thumbnail((190, 250))

        draw = ImageDraw.Draw(image)
        marker_color = "#e74c3c" if status == "MANIPULATED" else "#2ecc71"
        draw.rectangle((0, 0, image.width - 1, image.height - 1), outline=marker_color, width=4)
        return image

    def _create_pdf_thumbnail_card(self, page_no, thumb_image, page_state):
        """Create card widget for each PDF page thumbnail."""
        card = ctk.CTkFrame(self.ver_pdf_preview)
        card.pack(fill="x", padx=4, pady=6)

        ctk_thumb = ctk.CTkImage(thumb_image, size=(thumb_image.width, thumb_image.height))
        self.pdf_preview_images.append(ctk_thumb)

        img_label = ctk.CTkLabel(card, text="", image=ctk_thumb)
        img_label.pack(padx=8, pady=(8, 6))

        status = page_state.get("status", "UNKNOWN")
        manip_pct = float(page_state.get("manipulation_percentage", 0.0))
        auth_pct = float(page_state.get("authenticity_percentage", 0.0))
        status_color = "#e74c3c" if status == "MANIPULATED" else "#2ecc71"
        if status == "UNKNOWN":
            status_color = "#f1c40f"

        info_text = (
            f"Page {page_no} | {status}\n"
            f"Authenticity: {auth_pct:.2f}% | Manipulation: {manip_pct:.2f}%"
        )
        ctk.CTkLabel(
            card,
            text=info_text,
            justify="left",
            text_color=status_color,
            font=("Consolas", 10),
        ).pack(anchor="w", padx=8, pady=(0, 8))

    def display_pdf_page_preview(self, pdf_path, content_analysis):
        """Show all PDF pages as image previews with manipulation marks."""
        self.clear_pdf_preview()
        status_map = self._build_page_status_map(content_analysis)
        if fitz is None:
            ctk.CTkLabel(
                self.ver_pdf_preview,
                text="Preview gambar PDF memerlukan PyMuPDF.\nInstall: pip install PyMuPDF",
                text_color="#f39c12",
                justify="left",
                wraplength=190,
            ).pack(anchor="w", padx=6, pady=6)
            return

        try:
            doc = fitz.open(pdf_path)
        except Exception as e:
            ctk.CTkLabel(
                self.ver_pdf_preview,
                text=f"Gagal membuka preview PDF: {e}",
                text_color="#e74c3c",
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
            thumb_image = self._render_pdf_page_image(page, page_state.get("status", "UNKNOWN"))
            self._create_pdf_thumbnail_card(idx, thumb_image, page_state)
            self.current_pdf_page_texts.append(
                {
                    "page_no": idx,
                    "status": page_state.get("status", "UNKNOWN"),
                }
            )

        doc.close()

    def display_image_ver(self, pil_image):
        ratio = pil_image.width / pil_image.height
        w = 220
        h = int(w / ratio)

        ctk_img = ctk.CTkImage(pil_image, size=(w, h))
        self.ver_preview_label.configure(image=ctk_img, text="")

    def toggle_ela_view(self):
        """Toggle between original and ELA view."""
        if not self.current_ver_ela:
            return

        if self.ver_showing_ela:
            self.display_image_ver(self.current_ver_image)
            self.btn_ver_ela.configure(text="ANALISIS VISUAL")
            self.ver_showing_ela = False
        else:
            self.display_image_ver(self.current_ver_ela)
            self.btn_ver_ela.configure(text="KEMBALI KE ASLI")
            self.ver_showing_ela = True

    def show_message(self, msg_type, title, message):
        """Show elegant message dialog."""
        dialog = ctk.CTkToplevel(self.app)
        dialog.title(title)
        dialog.geometry("450x250")
        dialog.resizable(False, False)
        dialog.transient(self.app)
        dialog.grab_set()

        dialog.update_idletasks()
        width = dialog.winfo_width()
        height = dialog.winfo_height()
        x = (dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (dialog.winfo_screenheight() // 2) - (height // 2)
        dialog.geometry(f"{width}x{height}+{x}+{y}")

        colors = {
            "success": {"bg": "#27ae60", "icon": "✓"},
            "error": {"bg": "#e74c3c", "icon": "✖"},
            "warning": {"bg": "#f39c12", "icon": "⚠"},
        }

        color = colors.get(msg_type, colors["warning"])

        header_frame = ctk.CTkFrame(
            dialog, height=80, corner_radius=0, fg_color=color["bg"]
        )
        header_frame.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(
            header_frame,
            text=color["icon"],
            font=("Arial Black", 48),
            text_color="white",
        ).pack(pady=15)

        content_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=30)

        ctk.CTkLabel(
            content_frame,
            text=title,
            font=("Arial Black", 14),
            text_color=color["bg"],
        ).pack(pady=(10, 5))

        ctk.CTkLabel(
            content_frame,
            text=message,
            font=("Arial", 11),
            text_color="#ecf0f1",
        ).pack(pady=5)

        ctk.CTkButton(
            content_frame,
            text="OK",
            width=200,
            height=100,
            fg_color=color["bg"],
            hover_color=color["bg"],
            font=("Arial", 12, "bold"),
            command=dialog.destroy,
        ).pack(pady=20)
