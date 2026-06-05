"""File comparison window with block visualization."""
import customtkinter as ctk
from tkinter import filedialog
from PIL import Image
import os


class CompareWindow(ctk.CTkToplevel):
    """Window for comparing two files with block-level analysis."""
    
    def __init__(self, parent, orchestrator):
        """Initialize comparison window.
        
        Args:
            parent: Parent window
            orchestrator: ForensicOrchestrator instance
        """
        super().__init__(parent)
        
        self.orchestrator = orchestrator
        self.file1_path = None
        self.file2_path = None
        self.comparison_result = None
        
        # Window setup
        self.title("DOCUMENT COMPARISON - BLOCK ANALYSIS")
        self.geometry("1400x800")
        
        # Make it modal
        self.transient(parent)
        self.grab_set()
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup UI components."""
        # Header
        header = ctk.CTkFrame(self, height=60, corner_radius=0, fg_color="#1a1a1a")
        header.pack(fill="x")
        ctk.CTkLabel(header, text="🔍 BLOCK-LEVEL DOCUMENT COMPARISON",
                     font=("Arial Black", 18), text_color="#3498db").pack(pady=15)
        
        # Main container
        main = ctk.CTkFrame(self)
        main.pack(fill="both", expand=True, padx=20, pady=20)
        main.grid_columnconfigure(0, weight=1)
        main.grid_columnconfigure(1, weight=1)
        main.grid_rowconfigure(2, weight=1)
        
        # File 1 Section
        self.setup_file_section(main, 0, "FILE 1 (BASELINE)", 
                               lambda: self.select_file(1))
        
        # File 2 Section
        self.setup_file_section(main, 1, "FILE 2 (COMPARISON)",
                               lambda: self.select_file(2))
        
        # Compare Button
        self.btn_compare = ctk.CTkButton(
            main, text="⚡ ANALYZE DIFFERENCES", height=50,
            font=("Arial Black", 16), fg_color="#e74c3c",
            hover_color="#c0392b", command=self.compare_files,
            state="disabled"
        )
        self.btn_compare.grid(row=1, column=0, columnspan=2, pady=20, sticky="ew")
        
        # Results Section
        self.setup_results_section(main)
    
    def setup_file_section(self, parent, column, title, command):
        """Setup file selection section.
        
        Args:
            parent: Parent widget
            column: Grid column
            title: Section title
            command: Button command
        """
        frame = ctk.CTkFrame(parent)
        frame.grid(row=0, column=column, padx=10, pady=10, sticky="nsew")
        
        ctk.CTkLabel(frame, text=title, font=("Arial", 14, "bold")).pack(pady=10)
        
        btn = ctk.CTkButton(frame, text="📂 SELECT FILE", command=command, height=40)
        btn.pack(padx=20, pady=10)
        
        label = ctk.CTkLabel(frame, text="No file selected", 
                            font=("Arial", 11), text_color="gray")
        label.pack(pady=5)
        
        preview = ctk.CTkLabel(frame, text="[Preview]", width=300, height=300,
                              fg_color="black", corner_radius=8)
        preview.pack(padx=20, pady=20)
        
        if column == 0:
            self.lbl_file1 = label
            self.preview1 = preview
        else:
            self.lbl_file2 = label
            self.preview2 = preview
    
    def setup_results_section(self, parent):
        """Setup results display section."""
        results_frame = ctk.CTkFrame(parent)
        results_frame.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=10)
        results_frame.grid_columnconfigure(0, weight=1)
        results_frame.grid_columnconfigure(1, weight=1)
        results_frame.grid_rowconfigure(1, weight=1)
        
        # Results Header
        header = ctk.CTkFrame(results_frame, fg_color="#2c3e50", height=60)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        
        ctk.CTkLabel(header, text="ANALYSIS RESULTS", 
                     font=("Arial Black", 14)).pack(side="left", padx=20, pady=15)
        
        self.lbl_similarity = ctk.CTkLabel(header, text="Similarity: N/A",
                                          font=("Arial", 12, "bold"))
        self.lbl_similarity.pack(side="right", padx=20)
        
        # Visualization Panel
        viz_frame = ctk.CTkFrame(results_frame)
        viz_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 5))
        
        ctk.CTkLabel(viz_frame, text="DIFFERENCE VISUALIZATION",
                     font=("Arial", 12, "bold")).pack(pady=10)
        
        self.viz_canvas = ctk.CTkLabel(viz_frame, text="[Awaiting Analysis]",
                                       width=600, height=400, fg_color="black")
        self.viz_canvas.pack(padx=10, pady=10, fill="both", expand=True)
        
        # Switch visualization type
        self.viz_type = ctk.StringVar(value="overlay")
        viz_controls = ctk.CTkFrame(viz_frame, fg_color="transparent")
        viz_controls.pack(pady=10)
        
        ctk.CTkRadioButton(viz_controls, text="Overlay", variable=self.viz_type,
                          value="overlay", command=self.update_visualization).pack(side="left", padx=10)
        ctk.CTkRadioButton(viz_controls, text="Heatmap", variable=self.viz_type,
                          value="heatmap", command=self.update_visualization).pack(side="left", padx=10)
        
        # Details Panel
        details_frame = ctk.CTkFrame(results_frame)
        details_frame.grid(row=1, column=1, sticky="nsew", padx=(5, 0))
        
        ctk.CTkLabel(details_frame, text="DETAILED REPORT",
                     font=("Arial", 12, "bold")).pack(pady=10)
        
        self.txt_details = ctk.CTkTextbox(details_frame, font=("Consolas", 11))
        self.txt_details.pack(padx=10, pady=10, fill="both", expand=True)
    
    def select_file(self, file_num):
        """Handle file selection.
        
        Args:
            file_num (int): 1 or 2
        """
        path = filedialog.askopenfilename()
        if not path:
            return
        
        if file_num == 1:
            self.file1_path = path
            self.lbl_file1.configure(text=os.path.basename(path))
            self.display_preview(path, self.preview1)
        else:
            self.file2_path = path
            self.lbl_file2.configure(text=os.path.basename(path))
            self.display_preview(path, self.preview2)
        
        # Enable compare button if both files selected
        if self.file1_path and self.file2_path:
            self.btn_compare.configure(state="normal")
    
    def display_preview(self, filepath, label):
        """Display file preview.
        
        Args:
            filepath (str): Path to file
            label: Label widget for preview
        """
        from ..utils.file_utils import is_image_file
        
        if is_image_file(filepath):
            try:
                img = Image.open(filepath)
                # Resize to fit preview
                img.thumbnail((300, 300))
                ctk_img = ctk.CTkImage(img, size=(img.width, img.height))
                label.configure(image=ctk_img, text="")
            except Exception as e:
                label.configure(text=f"Error: {e}")
        else:
            label.configure(text="[PDF Document]")
    
    def compare_files(self):
        """Execute file comparison."""
        self.btn_compare.configure(state="disabled", text="⏳ ANALYZING...")
        self.update()
        
        # Perform comparison
        self.comparison_result = self.orchestrator.compare_files(
            self.file1_path, self.file2_path
        )
        
        # Update UI with results
        self.display_results()
        
        self.btn_compare.configure(state="normal", text="⚡ ANALYZE DIFFERENCES")
    
    def display_results(self):
        """Display comparison results."""
        result = self.comparison_result
        
        if result["identical_hash"] and not result.get("pdf_content_comparison"):
            self.lbl_similarity.configure(text="Similarity: 100% (IDENTICAL)", 
                                         text_color="#2ecc71")
            self.txt_details.delete("1.0", "end")
            self.txt_details.insert("1.0", "FILES ARE IDENTICAL\n\nBoth files have the same SHA-256 hash.")
            return
        
        # Display block comparison results
        report = f"FILE COMPARISON REPORT\n{'='*60}\n\n"
        report += f"File 1: {result['file1']}\n"
        report += f"Hash 1: {result['hash1']}\n\n"
        report += f"File 2: {result['file2']}\n"
        report += f"Hash 2: {result['hash2']}\n\n"

        # PDF content-based comparison results
        if result.get("pdf_content_comparison"):
            pdf_cmp = result["pdf_content_comparison"]

            if pdf_cmp.get("error"):
                report += f"[PDF CONTENT ANALYSIS FAILED]\n"
                report += f"Reason: {pdf_cmp['error']}\n\n"
                self.lbl_similarity.configure(
                    text="Authenticity: N/A",
                    text_color="gray"
                )
            else:
                authenticity = pdf_cmp.get("authenticity_percentage", 0.0)
                manipulation = pdf_cmp.get("manipulation_percentage", 0.0)
                total_segments = pdf_cmp.get("total_segments", 0)
                modified_segments = pdf_cmp.get("modified_segments", 0)
                modified_segments_weighted = pdf_cmp.get("modified_segments_weighted", 0.0)

                score_color = "#2ecc71" if authenticity >= 90 else ("#f39c12" if authenticity >= 70 else "#e74c3c")
                self.lbl_similarity.configure(
                    text=f"Authenticity: {authenticity:.2f}% | Manipulation: {manipulation:.2f}%",
                    text_color=score_color
                )

                report += "[ANALISIS HASH KONTEN PDF]\n"
                
                page_integrity = pdf_cmp.get("page_integrity", [])
                total_pages = len(page_integrity)
                modified_pages = len([p for p in page_integrity if float(p.get("manipulation_percentage", 0.0)) > 0])
                
                report += f"Total Halaman: {total_pages}\n"
                report += f"Halaman Dimodifikasi: {modified_pages}\n"
                report += f"Weighted Modified Segments: {modified_segments_weighted:.2f}\n"
                report += f"Skor Keaslian: {authenticity:.2f}%\n"
                report += f"Skor Manipulasi: {manipulation:.2f}%\n"
                
                if manipulation == 0:
                    category = "Aman / Tidak Terdeteksi"
                elif manipulation <= 30:
                    category = "Rendah"
                elif manipulation <= 60:
                    category = "Sedang"
                else:
                    category = "Tinggi"
                report += f"Kategori Manipulasi: {category}\n\n"

                report += "[LAPORAN INTEGRITAS HALAMAN]\n"
                for page_item in pdf_cmp.get("page_integrity", []):
                    manip_pct = float(page_item.get("manipulation_percentage", 0.0))
                    page_no = page_item.get('page_no', '?')
                    status = "ASLI"
                    
                    # Count how many segments on this page are modified
                    page_segments = [s for s in pdf_cmp.get("manipulated_sections", []) 
                                   if s.get("page_no") == page_no]
                    
                    if manip_pct > 0:
                        status = f"TERMANIPULASI ({len(page_segments)} bagian)"
                        
                    report += (
                        f"  • Halaman {page_no}: {status} | "
                        f"Keaslian: {page_item.get('authenticity_percentage', 0.0):.2f}% | "
                        f"Manipulasi: {page_item.get('manipulation_percentage', 0.0):.2f}%\n"
                    )

                manipulated_sections = pdf_cmp.get("manipulated_sections", [])
                if manipulated_sections:
                    report += "\n[BAGIAN TERMANIPULASI]\n"
                    for idx, section in enumerate(manipulated_sections, 1):
                        report += (
                            f"  {idx}. Halaman {section.get('page_no', '?')} -> "
                            f"{section.get('label', 'Unknown Segment')} "
                            f"[{section.get('status', 'diubah')}]\n"
                        )
                        explanation = section.get("explanation")
                        if explanation:
                            report += f"     Alasan: {explanation}\n"
                else:
                    report += "\n[TIDAK DITEMUKAN KONTEN YANG DIMANIPULASI]\n"
        
        # Image comparison results
        if result.get("image_comparison"):
            img_cmp = result["image_comparison"]
            
            # Check if comparison was successful
            if img_cmp.get("identical") is not None:
                similarity = img_cmp.get("similarity_percentage", 0)
                
                self.lbl_similarity.configure(
                    text=f"Similarity: {similarity:.2f}%",
                    text_color="#2ecc71" if similarity > 90 else "#e74c3c"
                )
                
                report += f"[IMAGE BLOCK ANALYSIS]\n"
                
                if img_cmp.get("grid_size"):
                    report += f"Grid Size: {img_cmp['grid_size'][0]}x{img_cmp['grid_size'][1]}\n"
                
                if img_cmp.get("total_blocks"):
                    report += f"Total Blocks: {img_cmp['total_blocks']}\n"
                    report += f"Different Blocks: {img_cmp.get('different_blocks', 0)}\n"
                
                report += f"Similarity: {similarity:.2f}%\n\n"
                
                # Show modified regions
                if img_cmp.get("differences") and len(img_cmp["differences"]) > 0:
                    report += f"[MODIFIED REGIONS]\n"
                    for i, diff in enumerate(img_cmp["differences"][:10], 1):  # Show first 10
                        pos = diff.get('position', (0, 0))
                        bounds = diff.get('bounds', (0, 0, 0, 0))
                        report += f"  {i}. Block ({pos[0]}, {pos[1]}) - Position: {bounds}\n"
                    
                    if len(img_cmp["differences"]) > 10:
                        report += f"  ... and {len(img_cmp['differences']) - 10} more modified blocks\n"
                else:
                    report += f"[NO DIFFERENCES DETECTED]\n"
            
            elif img_cmp.get("reason"):
                # Comparison failed with reason
                report += f"[IMAGE COMPARISON FAILED]\n"
                report += f"Reason: {img_cmp['reason']}\n"
                
                if "grid" in img_cmp:
                    report += f"Grid 1: {img_cmp.get('grid1', 'N/A')}\n"
                    report += f"Grid 2: {img_cmp.get('grid2', 'N/A')}\n"
                
                self.lbl_similarity.configure(
                    text="Similarity: N/A (Incompatible files)",
                    text_color="gray"
                )
        
        # Byte-level block comparison
        if result.get("block_comparison"):
            blk_cmp = result["block_comparison"]
            report += f"\n[BYTE-LEVEL ANALYSIS]\n"
            
            # Check if comparison has the expected keys
            if blk_cmp.get("identical") is not None:
                if blk_cmp.get("total_blocks"):
                    report += f"Total Blocks: {blk_cmp['total_blocks']}\n"
                    report += f"Different Blocks: {blk_cmp.get('different_blocks', 0)}\n"
                
                if blk_cmp.get("similarity_percentage") is not None:
                    report += f"Byte Similarity: {blk_cmp['similarity_percentage']:.2f}%\n"
                
                # Show some different blocks
                if blk_cmp.get("differences") and len(blk_cmp["differences"]) > 0:
                    report += f"\nFirst 5 different blocks:\n"
                    for diff in blk_cmp["differences"][:5]:
                        block_num = diff.get("block", "?")
                        report += f"  • Block #{block_num}\n"
            
            elif blk_cmp.get("reason"):
                report += f"Reason: {blk_cmp['reason']}\n"
                if blk_cmp.get("block_count_diff"):
                    report += f"Block count difference: {blk_cmp['block_count_diff']}\n"
        
        # If no similarity was set, set default
        if (not result.get("pdf_content_comparison")) and (
            not hasattr(self.lbl_similarity, 'cget') or "N/A" in self.lbl_similarity.cget("text")
        ):
            if result.get("image_comparison") and result["image_comparison"].get("similarity_percentage"):
                similarity = result["image_comparison"]["similarity_percentage"]
                self.lbl_similarity.configure(
                    text=f"Similarity: {similarity:.2f}%",
                    text_color="#2ecc71" if similarity > 90 else "#e74c3c"
                )
            else:
                self.lbl_similarity.configure(
                    text="Similarity: Cannot calculate",
                    text_color="gray"
                )
        
        self.txt_details.delete("1.0", "end")
        self.txt_details.insert("1.0", report)
        
        # Display visualization if available
        if result.get("visualization"):
            self.update_visualization()
        elif not result.get("pdf_content_comparison"):
            self.viz_canvas.configure(text="[No visualization available]")
    
    def update_visualization(self):
        """Update visualization based on selected type."""
        if not self.comparison_result or not self.comparison_result.get("visualization"):
            return
        
        viz_type = self.viz_type.get()
        viz_data = self.comparison_result["visualization"]
        
        img = viz_data.get("difference_overlay") if viz_type == "overlay" else viz_data.get("heatmap")
        
        if img:
            # Resize for display
            img.thumbnail((600, 400))
            ctk_img = ctk.CTkImage(img, size=(img.width, img.height))
            self.viz_canvas.configure(image=ctk_img, text="")
