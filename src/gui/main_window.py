"""Main window layout and components."""
import customtkinter as ctk
from tkinter import filedialog
from PIL import Image
import os

from ..modules.integration import ForensicOrchestrator
from ..utils.file_utils import is_image_file, get_filename


class PasswordDialog(ctk.CTkToplevel):
    """Elegant password input dialog."""
    
    def __init__(self, parent, title="Security Check"):
        super().__init__(parent)
        
        self.result = None
        self.title(title)
        self.geometry("450x280")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.center_window()
        
        # Header
        header_frame = ctk.CTkFrame(self, height=60, corner_radius=0, fg_color="#1a1a1a")
        header_frame.pack(fill="x", pady=(0, 20))
        ctk.CTkLabel(header_frame, text="🔒 SECURITY AUTHENTICATION",
                     font=("Arial Black", 16), text_color="#3498db").pack(pady=15)
        
        # Content
        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=30)
        
        ctk.CTkLabel(content_frame, text="Masukkan password baseline untuk melanjutkan:",
                     font=("Arial", 12), text_color="#ecf0f1").pack(pady=(10, 20))
        
        # Password entry
        entry_frame = ctk.CTkFrame(content_frame, fg_color="#2c3e50", corner_radius=8)
        entry_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(entry_frame, text="🔑", font=("Arial", 20)).pack(side="left", padx=(10, 5))
        
        self.password_entry = ctk.CTkEntry(entry_frame, placeholder_text="Enter password...",
                                          show="●", width=340, height=40, font=("Arial", 13),
                                          border_width=0, fg_color="transparent")
        self.password_entry.pack(side="left", padx=(5, 10), fill="x", expand=True)
        self.password_entry.focus()
        
        # Toggle button
        self.show_password_var = ctk.BooleanVar(value=False)
        self.toggle_btn = ctk.CTkButton(entry_frame, text="👁", width=40, height=40,
                                       fg_color="transparent", hover_color="#34495e",
                                       command=self.toggle_password_visibility, font=("Arial", 16))
        self.toggle_btn.pack(side="right", padx=5)
        
        # Buttons
        button_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
        button_frame.pack(fill="x", pady=(20, 10))
        
        ctk.CTkButton(button_frame, text="CANCEL", width=130, height=40,
                     fg_color="#7f8c8d", hover_color="#95a5a6",
                     font=("Arial", 12, "bold"), command=self.on_cancel).pack(side="left", padx=(0, 10))
        
        ctk.CTkButton(button_frame, text="VERIFY", width=220, height=40,
                     fg_color="#27ae60", hover_color="#2ecc71",
                     font=("Arial", 12, "bold"), command=self.on_ok).pack(side="right")
        
        self.password_entry.bind("<Return>", lambda e: self.on_ok())
        self.bind("<Escape>", lambda e: self.on_cancel())
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
    
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
    
    def toggle_password_visibility(self):
        if self.show_password_var.get():
            self.password_entry.configure(show="●")
            self.toggle_btn.configure(text="👁")
            self.show_password_var.set(False)
        else:
            self.password_entry.configure(show="")
            self.toggle_btn.configure(text="👁‍🗨")
            self.show_password_var.set(True)
    
    def on_ok(self):
        self.result = self.password_entry.get()
        self.grab_release()
        self.destroy()
    
    def on_cancel(self):
        self.result = None
        self.grab_release()
        self.destroy()
    
    def get_input(self):
        self.wait_window()
        return self.result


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
        
        # Password authentication
        self.authenticated_password = None
        self.registration_locked = True
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup main UI components."""
        # Header
        header_frame = ctk.CTkFrame(self.app, height=50, corner_radius=0, fg_color="#1a1a1a")
        header_frame.pack(side="top", fill="x")
        ctk.CTkLabel(header_frame, text="DIGITAL DOCUMENT VERIFIER",
                     font=("Arial Black", 20), text_color="#3498db").pack(pady=10)
        
        # Tabview
        self.tabview = ctk.CTkTabview(self.app, width=1000, height=600, 
                                       command=self.on_tab_change)
        self.tabview.pack(padx=20, pady=20, fill="both", expand=True)
        
        self.tab_reg = self.tabview.add("REGISTRASI FILE (ORIGINAL)")
        self.tab_ver = self.tabview.add("VERIFIKASI FILE")
        self.tab_cmp = self.tabview.add("PERBANDINGAN FILE")
        
        self.setup_registration_tab()
        self.setup_verification_tab()
        self.setup_comparison_tab()
        
        # Trigger authentication check for initial tab (after UI is ready)
        self.app.after(100, self.check_initial_tab)
    
    def check_initial_tab(self):
        """Check if initial tab is registration and show password dialog."""
        current_tab = self.tabview.get()
        if current_tab == "REGISTRASI FILE (ORIGINAL)" and self.registration_locked:
            self.show_password_dialog()
    
    def on_tab_change(self):
        """Handle tab change event."""
        current_tab = self.tabview.get()
        
        # Jika user pindah ke tab REGISTRASI dan belum terautentikasi
        if current_tab == "REGISTRASI FILE (ORIGINAL)" and self.registration_locked:
            self.show_password_dialog()
    
    def show_password_dialog(self):
        """Show password authentication dialog."""
        # Tampilkan dialog password
        dialog = PasswordDialog(self.app, title="Baseline Authentication")
        password = dialog.get_input()
        
        if not password:
            # Jika user cancel, pindah ke tab lain
            self.show_message("warning", "AUTHENTICATION REQUIRED",
                            "Anda harus memasukkan password untuk mengakses tab Registrasi.")
            # Pindah ke tab verifikasi
            self.tabview.set("VERIFIKASI FILE")
            return
        
        # Verifikasi password dengan orchestrator
        from ..modules.integration import ForensicOrchestrator
        temp_orchestrator = ForensicOrchestrator()
        
        # Cek apakah password benar (kita coba dengan dummy register)
        # Atau bisa gunakan method khusus untuk verify password saja
        if temp_orchestrator.verify_baseline_password(password):
            self.authenticated_password = password
            self.registration_locked = False
            self.show_message("success", "AUTHENTICATION SUCCESS",
                            "Anda sekarang dapat mendaftarkan file baseline.")
        else:
            self.show_message("error", "AUTHENTICATION FAILED",
                            "Password salah. Akses ditolak.")
            # Pindah ke tab verifikasi
            self.tabview.set("VERIFIKASI FILE")
    
    def setup_registration_tab(self):
        """Setup registration tab UI."""
        self.tab_reg.grid_columnconfigure(0, weight=1)
        
        # Info banner
        info_frame = ctk.CTkFrame(self.tab_reg, fg_color="#2c3e50")
        info_frame.grid(row=0, column=0, padx=20, pady=10, sticky="ew")
        ctk.CTkLabel(info_frame, text="UNGGAH FILE ASLI/ORIGINAL KE DATABASE LOKAL.",
                     font=("Arial", 12, "bold")).pack(pady=10)
        
        # Upload button
        self.btn_reg_upload = ctk.CTkButton(self.tab_reg, text="📂 PILIH FILE ASLI (ORIGINAL)",
                                           command=self.reg_select_file, height=40, font=("Arial", 14))
        self.btn_reg_upload.grid(row=1, column=0, padx=20, pady=20)
        
        self.lbl_reg_filename = ctk.CTkLabel(self.tab_reg, text="Tidak ada file dipilih", font=("Arial", 12))
        self.lbl_reg_filename.grid(row=2, column=0)
        
        # Input frame
        self.frame_reg_input = ctk.CTkFrame(self.tab_reg)
        self.frame_reg_input.grid(row=3, column=0, padx=20, pady=20)
        
        ctk.CTkLabel(self.frame_reg_input, text="Deskripsi/Catatan File:", anchor="w").pack(fill="x", padx=10, pady=5)
        self.entry_reg_desc = ctk.CTkEntry(self.frame_reg_input, width=400,
                                          placeholder_text="Contoh: Peta Operasi Wilayah A (Tgl 12/12)")
        self.entry_reg_desc.pack(padx=10, pady=10)
        
        self.lbl_reg_hash_preview = ctk.CTkLabel(self.frame_reg_input, text="Hash: -", text_color="gray")
        self.lbl_reg_hash_preview.pack(pady=5)
        
        # Save button
        self.btn_reg_save = ctk.CTkButton(self.tab_reg, text="SIMPAN KE DATABASE",
                                         command=self.reg_save_action, state="disabled", fg_color="green")
        self.btn_reg_save.grid(row=4, column=0, pady=20)
    
    def setup_verification_tab(self):
        """Setup verification tab UI."""
        self.tab_ver.grid_columnconfigure(1, weight=1)
        self.tab_ver.grid_rowconfigure(0, weight=1)
        
        # Sidebar
        self.ver_sidebar = ctk.CTkFrame(self.tab_ver, width=250)
        self.ver_sidebar.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        ctk.CTkLabel(self.ver_sidebar, text="INPUT FILE", font=("Arial", 14, "bold")).pack(pady=10)
        
        self.btn_ver_upload = ctk.CTkButton(self.ver_sidebar, text="📂 BUKA FILE",
                                           command=self.ver_select_file)
        self.btn_ver_upload.pack(padx=20, pady=10)
        
        self.ver_preview_label = ctk.CTkLabel(self.ver_sidebar, text="[Preview Area]",
                                             width=220, height=220, fg_color="black")
        self.ver_preview_label.pack(padx=10, pady=20)
        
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
        self.lbl_verdict = ctk.CTkLabel(self.frame_verdict, text="MENUNGGU FILE...",
                                       font=("Arial Black", 24), text_color="gray")
        self.lbl_verdict.pack(anchor="w")
        
        # Database info
        self.frame_db_info = ctk.CTkFrame(self.ver_main, border_width=2, border_color="gray")
        self.frame_db_info.grid(row=1, column=0, sticky="ew", padx=10, pady=10)
        ctk.CTkLabel(self.frame_db_info, text="PENCARIAN DATABASE:",
                 font=("Arial", 12, "bold")).pack(anchor="w", padx=10, pady=5)
        self.lbl_db_result = ctk.CTkLabel(self.frame_db_info, text="-",
                                     font=("Consolas", 12), justify="left")
        self.lbl_db_result.pack(anchor="w", padx=10, pady=5)
        
        # report
        ctk.CTkLabel(self.ver_main, text="Analisis Forensik Mendalam:",
                 font=("Arial", 12, "bold")).grid(row=2, column=0, sticky="w", padx=10)
        self.txt_ver_report = ctk.CTkTextbox(self.ver_main, height=300, font=("Consolas", 12))
        self.txt_ver_report.grid(row=3, column=0, sticky="nsew", padx=10, pady=10)
    
    def setup_comparison_tab(self):
        """Setup file comparison tab."""
        self.tab_cmp.grid_columnconfigure(0, weight=1)
        
        # Info banner
        info_frame = ctk.CTkFrame(self.tab_cmp, fg_color="#2c3e50")
        info_frame.grid(row=0, column=0, padx=20, pady=10, sticky="ew")
        ctk.CTkLabel(info_frame, 
                     text="BANDINGKAN DUA FILE UNTUK MENDETEKSI PERBEDAAN LEVEL BLOK.",
                     font=("Arial", 12, "bold")).pack(pady=10)
        
        # Description
        desc_frame = ctk.CTkFrame(self.tab_cmp, fg_color="transparent")
        desc_frame.grid(row=1, column=0, padx=20, pady=20)
        
        ctk.CTkLabel(desc_frame, 
                     text="Fitur ini memungkinkan Anda membandingkan dua file secara mendalam:\n\n"
                          "• Analisis blok per blok untuk mendeteksi manipulasi lokal\n"
                          "• Visualisasi area yang berbeda dengan overlay merah\n"
                          "• Heatmap untuk melihat distribusi perbedaan\n"
                          "• Perhitungan persentase similarity",
                     font=("Arial", 11),
                     justify="left").pack(padx=20, pady=10)
        
        # Launch button
        self.btn_launch_compare = ctk.CTkButton(
            self.tab_cmp,
            text="🚀 BUKA COMPARISON TOOL",
            height=60,
            font=("Arial Black", 16),
            fg_color="#9b59b6",
            hover_color="#8e44ad",
            command=self.launch_comparison_window
        )
        self.btn_launch_compare.grid(row=2, column=0, pady=40)
    
    def launch_comparison_window(self):
        """Launch the comparison window."""
        from .compare_window import CompareWindow
        CompareWindow(self.app, self.orchestrator)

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
        """Handle save action for registration."""
        desc = self.entry_reg_desc.get()
        if not desc:
            self.show_message("warning", "MISSING INFORMATION",
                            "Mohon isi deskripsi file terlebih dahulu.")
            return
        
        # Gunakan password yang sudah terautentikasi
        result = self.orchestrator.register_file(
            self.reg_file_path, 
            desc, 
            self.authenticated_password
        )
        
        if not result["success"]:
            self.show_message("error", "REGISTRATION FAILED", 
                            result.get("error", "Unknown error"))
            return
        
        self.show_message("success", "BASELINE FILE REGISTERED",
                        "File berhasil disimpan ke database lokal.")
        
        # Reset form
        self.entry_reg_desc.delete(0, "end")
        self.btn_reg_save.configure(state="disabled")
        self.lbl_reg_filename.configure(text="Tidak ada file dipilih")
        self.lbl_reg_hash_preview.configure(text="Hash: -")
        self.reg_file_path = None
        self.reg_calculated_hash = None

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

        # Update preview
        if is_image_file(self.ver_file_path):
            img = Image.open(self.ver_file_path)
            self.current_ver_image = img.copy()

            from ..modules.document_compare import CompareEngine
            self.current_ver_ela = CompareEngine.generate_ela(self.ver_file_path)

            self.display_image_ver(self.current_ver_image)
            self.btn_ver_ela.configure(state="normal", fg_color="#c0392b")
        else:
            self.ver_preview_label.configure(image=None, text="Dokumen PDF")
            self.btn_ver_ela.configure(state="disabled", fg_color="gray")

        # Update database info
        if results["db_match"]:
            db_msg = (
                "COCOK! Ditemukan di Database.\n"
                f"File Asli: {results['db_match']['filename']}\n"
                f"Desc: {results['db_match']['description']}\n"
                f"Terdaftar: {results['db_match']['registered_at']}"
            )
            self.frame_db_info.configure(border_color="#2ecc71")
        else:
            db_msg = (
                "TIDAK DITEMUKAN DI DATABASE.\n"
                "File ini tidak terdaftar atau telah dimodifikasi dari aslinya."
            )
            self.frame_db_info.configure(border_color="#e74c3c")

        self.lbl_db_result.configure(text=db_msg)

        # Update verdict
        verdict_colors = {
            "AUTHENTIC": "#2ecc71",
            "MANIPULATED": "#e74c3c",
            "COMPRESSED": "orange",
            "UNKNOWN": "yellow",
        }

        verdict_text = {
            "AUTHENTIC": "AUTHENTIC (VERIFIED)",
            "MANIPULATED": "MANIPULATED (FORENSIC FAIL)",
            "COMPRESSED": "UNKNOWN (WA COMPRESSION)",
            "UNKNOWN": "UNKNOWN (NOT FOUND)",
        }

        self.lbl_verdict.configure(
            text=verdict_text.get(results["verdict"], "UNKNOWN"),
            text_color=verdict_colors.get(results["verdict"], "gray"),
        )

        # Generate report
        report = f"SHA-256: {results['hash']}\n\n"
        report += f"[METADATA ANALYSIS]\n{results['metadata']}\n"

        if results["risk_flags"]:
            report += "\n[RISK FACTORS DETECTED]\n"
            report += "\n".join([f"❌ {r}" for r in results["risk_flags"]])

        if results["filename_analysis"]:
            report += "\n\n[FILENAME ANALYSIS]\n"
            report += "\n".join([f"ℹ️ {obs}" for obs in results["filename_analysis"]])

        self.txt_ver_report.insert("1.0", report)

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
            self.btn_ver_ela.configure(text="🔙 KEMBALI KE ASLI")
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
            height=40,
            fg_color=color["bg"],
            hover_color=color["bg"],
            font=("Arial", 12, "bold"),
            command=dialog.destroy,
        ).pack(pady=20)
