"""Block-based hash segmentation for large files."""
import hashlib
import difflib
import re
from PIL import Image, ImageDraw, ImageFont
import io
from PyPDF2 import PdfReader


class HashSegmentation:
    """Segment files into blocks for detailed analysis."""

    PDF_SIMILARITY_THRESHOLD = 0.55
    PDF_MIN_PARTIAL_CHANGE = 0.02
    PDF_SEGMENT_WEIGHTS = {
        "paragraph": 1.0,
        "table": 1.5,
        "text": 0.8,
        "page": 0.0,
    }
    
    @staticmethod
    def calculate_block_hashes(filepath, block_size=4096):
        """Calculate hash for each block of file.
        
        Args:
            filepath (str): Path to file
            block_size (int): Size of each block in bytes
            
        Returns:
            list: List of (block_number, hash) tuples
        """
        block_hashes = []
        block_num = 0
        
        try:
            with open(filepath, "rb") as f:
                while True:
                    block = f.read(block_size)
                    if not block:
                        break
                    
                    block_hash = hashlib.sha256(block).hexdigest()
                    block_hashes.append((block_num, block_hash))
                    block_num += 1
            
            return block_hashes
        except Exception as e:
            print(f"Error in block hashing: {e}")
            return []
    
    @staticmethod
    def calculate_image_block_hashes(filepath, grid_size=(8, 8)):
        """Calculate hash for image divided into grid blocks.
        
        Args:
            filepath (str): Path to image file
            grid_size (tuple): (rows, cols) for grid division
            
        Returns:
            dict: Contains block_hashes, dimensions, and metadata
        """
        try:
            img = Image.open(filepath).convert("RGB")
            width, height = img.size
            rows, cols = grid_size
            
            block_width = width // cols
            block_height = height // rows
            
            block_hashes = []
            
            for row in range(rows):
                for col in range(cols):
                    # Calculate block boundaries
                    left = col * block_width
                    top = row * block_height
                    right = left + block_width if col < cols - 1 else width
                    bottom = top + block_height if row < rows - 1 else height
                    
                    # Extract block
                    block = img.crop((left, top, right, bottom))
                    
                    # Convert to bytes and hash
                    buffer = io.BytesIO()
                    block.save(buffer, format='PNG')
                    block_bytes = buffer.getvalue()
                    block_hash = hashlib.sha256(block_bytes).hexdigest()
                    
                    block_hashes.append({
                        'position': (row, col),
                        'bounds': (left, top, right, bottom),
                        'hash': block_hash,
                        'size': (right - left, bottom - top)
                    })
            
            return {
                'block_hashes': block_hashes,
                'grid_size': grid_size,
                'image_size': (width, height),
                'block_dimensions': (block_width, block_height)
            }
        except Exception as e:
            print(f"Error in image block hashing: {e}")
            return None
    
    @staticmethod
    def compare_block_hashes(blocks1, blocks2):
        """Compare two sets of block hashes.
        
        Args:
            blocks1 (list): First set of block hashes
            blocks2 (list): Second set of block hashes
            
        Returns:
            dict: Comparison results with differences
        """
        if len(blocks1) != len(blocks2):
            return {
                "identical": False,
                "reason": "Different file sizes",
                "block_count_diff": abs(len(blocks1) - len(blocks2))
            }
        
        differences = []
        for (num1, hash1), (num2, hash2) in zip(blocks1, blocks2):
            if hash1 != hash2:
                differences.append({
                    "block": num1,
                    "hash1": hash1,
                    "hash2": hash2
                })
        
        return {
            "identical": len(differences) == 0,
            "total_blocks": len(blocks1),
            "different_blocks": len(differences),
            "differences": differences,
            "similarity_percentage": ((len(blocks1) - len(differences)) / len(blocks1) * 100) if len(blocks1) > 0 else 0
        }
    
    @staticmethod
    def compare_image_blocks(image_blocks1, image_blocks2):
        """Compare two sets of image block hashes.
        
        Args:
            image_blocks1 (dict): First image block data
            image_blocks2 (dict): Second image block data
            
        Returns:
            dict: Detailed comparison with difference map
        """
        if not image_blocks1 or not image_blocks2:
            return {"error": "Invalid block data"}
        
        if image_blocks1['grid_size'] != image_blocks2['grid_size']:
            return {
                "identical": False,
                "reason": "Different grid sizes",
                "grid1": image_blocks1['grid_size'],
                "grid2": image_blocks2['grid_size']
            }
        
        blocks1 = image_blocks1['block_hashes']
        blocks2 = image_blocks2['block_hashes']
        
        if len(blocks1) != len(blocks2):
            return {
                "identical": False,
                "reason": "Different block counts"
            }
        
        differences = []
        difference_map = []
        
        for b1, b2 in zip(blocks1, blocks2):
            is_different = b1['hash'] != b2['hash']
            
            if is_different:
                differences.append({
                    'position': b1['position'],
                    'bounds': b1['bounds'],
                    'hash1': b1['hash'],
                    'hash2': b2['hash']
                })
            
            difference_map.append({
                'position': b1['position'],
                'bounds': b1['bounds'],
                'is_different': is_different
            })
        
        total_blocks = len(blocks1)
        different_count = len(differences)
        
        return {
            "identical": different_count == 0,
            "total_blocks": total_blocks,
            "different_blocks": different_count,
            "similarity_percentage": ((total_blocks - different_count) / total_blocks * 100) if total_blocks > 0 else 0,
            "differences": differences,
            "difference_map": difference_map,
            "grid_size": image_blocks1['grid_size'],
            "image_size": image_blocks1['image_size']
        }

    @staticmethod
    def _normalize_text(text):
        """Normalize text but keep spaces and newlines sensitive for manipulation detection."""
        if not text:
            return ""

        # Standarisasi line ending saja agar konsisten
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        
        # Perbaikan hyphenation bawaan PDF
        normalized = re.sub(r"-\s*\n\s*(?=\w)", "", normalized)
        
        # CATATAN: Kode `re.sub(r"\s+", " ", normalized)` DIHAPUS.
        # Hal ini agar jumlah spasi ("   " vs " ") dan enter ("\n")
        # dihitung secara ketat sebagai perubahan/manipulasi (strict matching).
        
        return normalized.strip().lower()

    @staticmethod
    def _split_text_blocks(page_text):
        """Split page text into robust content blocks/paragraphs/sentences."""
        if not page_text:
            return []

        raw = page_text.replace("\r\n", "\n").replace("\r", "\n")
        
        # 1. First split by double newline for paragraphs
        para_chunks = [c.strip() for c in re.split(r"\n\s*\n+", raw) if c.strip()]
        
        all_chunks = []
        for para in para_chunks:
            # 2. Within each paragraph, try to split by sentences to get finer granularity
            # This handles cases where multiple changes occur in one large paragraph
            sentences = re.split(r'(?<=[.!?])\s+', para)
            if len(sentences) > 1:
                all_chunks.extend([s.strip() for s in sentences if s.strip()])
            else:
                all_chunks.append(para)

        # 3. If we still have very few chunks, try line-based splitting with a lower threshold
        if len(all_chunks) <= 1:
            lines = [line.strip() for line in raw.split("\n") if line.strip()]
            all_chunks = []
            current = []
            for line in lines:
                current.append(line)
                merged = " ".join(current)
                # Reduced threshold from 280 to 80 chars for much finer detection
                if len(merged) >= 80 or re.search(r"[.!?:;]$", line):
                    all_chunks.append(merged)
                    current = []
            if current:
                all_chunks.append(" ".join(current))

        blocks = []
        for block in all_chunks:
            canonical = HashSegmentation._normalize_text(block)
            if len(canonical) < 5: # Reduced from 10 to 5 to catch smaller changes
                continue
            blocks.append((block.strip(), canonical))

        return blocks

    @staticmethod
    def _classify_text_block(text):
        """Classify a text block into paragraph/table/text using lightweight heuristics."""
        sample = text or ""

        if "|" in sample or "\t" in sample:
            return "table"

        many_column_spaces = len(re.findall(r"\S\s{2,}\S", sample))
        numeric_tokens = len(re.findall(r"\b\d+[\d,./-]*\b", sample))
        line_count = max(1, sample.count("\n") + 1)

        if many_column_spaces >= 2 and numeric_tokens >= 3 and line_count >= 2:
            return "table"
        if len(sample.split()) >= 25:
            return "paragraph"
        return "text"

    @staticmethod
    def extract_pdf_content_hashes(filepath):
        """Extract page and text-block content hashes for PDF manipulation analysis."""
        # Try fitz (PyMuPDF) first for much better granularity and structure detection
        try:
            import fitz
            try:
                doc = fitz.open(filepath)
            except Exception as open_err:
                # Attempt to open with repair if possible (some corrupt PDFs can be saved)
                print(f"[FORENSIC] Attempting repair for corrupted PDF: {open_err}")
                try:
                    # fitz doesn't have a direct 'repair' arg in open(), 
                    # but sometimes incremental saving helps or just opening it works despite errors.
                    doc = fitz.open(filepath)
                except:
                    raise open_err

            if doc.is_closed:
                raise RuntimeError("Gagal membuka dokumen PDF.")

            segments = []
            
            for page_idx, page in enumerate(doc, start=1):
                try:
                    page_text = page.get_text()
                except Exception:
                    page_text = ""
                    
                canonical_page_text = HashSegmentation._normalize_text(page_text)
                page_hash = hashlib.sha256(canonical_page_text.encode("utf-8")).hexdigest()
                
                segments.append({
                    "segment_id": f"page-{page_idx}",
                    "page_no": page_idx,
                    "order_index": 0,
                    "segment_type": "page",
                    "label": f"Halaman {page_idx}",
                    "original_text": page_text,
                    "canonical_text": canonical_page_text,
                    "content_hash": page_hash,
                    "weight": HashSegmentation.PDF_SEGMENT_WEIGHTS["page"],
                })

                type_counters = {"paragraph": 0, "table": 0, "text": 0}
                
                # Get blocks from fitz - this is much more robust than raw text extraction
                try:
                    fitz_blocks = page.get_text("blocks")
                except Exception:
                    fitz_blocks = []

                for b_idx, b in enumerate(fitz_blocks, start=1):
                    # b = (x0, y0, x1, y1, "text", block_no, block_type)
                    if len(b) < 5: continue
                    block_text = b[4]
                    if not block_text or not block_text.strip():
                        continue
                    
                    # Split block into lines to detect even finer changes
                    lines = [line.strip() for line in block_text.split("\n") if line.strip()]
                    
                    for l_idx, line in enumerate(lines, start=1):
                        canonical_line = HashSegmentation._normalize_text(line)
                        if len(canonical_line) < 3:
                            continue
                            
                        segment_type = HashSegmentation._classify_text_block(line)
                        type_counters[segment_type] += 1
                        
                        label_prefix = {
                            "paragraph": "Paragraf",
                            "table": "Tabel",
                            "text": "Blok Teks",
                        }.get(segment_type, "Blok Teks")
                        label = f"{label_prefix} {type_counters[segment_type]}"
                        
                        content_hash = hashlib.sha256(canonical_line.encode("utf-8")).hexdigest()
                        segments.append({
                            "segment_id": f"p{page_idx}-b{b_idx}-l{l_idx}",
                            "page_no": page_idx,
                            "order_index": b_idx * 100 + l_idx,
                            "segment_type": segment_type,
                            "label": label,
                            "original_text": line,
                            "canonical_text": canonical_line,
                            "content_hash": content_hash,
                            "weight": HashSegmentation.PDF_SEGMENT_WEIGHTS.get(segment_type, 1.0),
                            "bbox": (b[0], b[1], b[2], b[3]) # Store bbox for highlighting
                        })
            
            page_count = len(doc)
            doc.close()
            return {
                "filepath": filepath,
                "page_count": page_count,
                "segments": segments,
            }
        except Exception as e:
            print(f"[FORENSIC] PyMuPDF failed, falling back to PdfReader: {e}")
            # Fallback to PdfReader if fitz is not available or fails
            try:
                reader = PdfReader(filepath)
            except Exception as e:
                return {
                    "error": f"Error reading PDF: {e}",
                    "filepath": filepath,
                    "page_count": 0,
                    "segments": [],
                }

            segments = []

            for page_idx, page in enumerate(reader.pages, start=1):
                try:
                    page_text = page.extract_text() or ""
                except Exception:
                    page_text = ""

                canonical_page_text = HashSegmentation._normalize_text(page_text)
                page_hash = hashlib.sha256(canonical_page_text.encode("utf-8")).hexdigest()
                segments.append({
                    "segment_id": f"page-{page_idx}",
                    "page_no": page_idx,
                    "order_index": 0,
                    "segment_type": "page",
                    "label": f"Halaman {page_idx}",
                    "original_text": page_text,
                    "canonical_text": canonical_page_text,
                    "content_hash": page_hash,
                    "weight": HashSegmentation.PDF_SEGMENT_WEIGHTS["page"],
                })

                type_counters = {"paragraph": 0, "table": 0, "text": 0}

                blocks = HashSegmentation._split_text_blocks(page_text)
                for block_idx, (original_block, canonical_block) in enumerate(blocks, start=1):
                    segment_type = HashSegmentation._classify_text_block(original_block)
                    type_counters[segment_type] += 1
                    label_prefix = {
                        "paragraph": "Paragraf",
                        "table": "Tabel",
                        "text": "Blok Teks",
                    }.get(segment_type, "Blok Teks")
                    label = f"{label_prefix} {type_counters[segment_type]}"

                    content_hash = hashlib.sha256(canonical_block.encode("utf-8")).hexdigest()
                    segments.append({
                        "segment_id": f"p{page_idx}-{segment_type}-{type_counters[segment_type]}",
                        "page_no": page_idx,
                        "order_index": block_idx,
                        "segment_type": segment_type,
                        "label": label,
                        "original_text": original_block,
                        "canonical_text": canonical_block,
                        "content_hash": content_hash,
                        "weight": HashSegmentation.PDF_SEGMENT_WEIGHTS.get(segment_type, 1.0),
                    })

            return {
                "filepath": filepath,
                "page_count": len(reader.pages),
                "segments": segments,
            }

    @staticmethod
    def _build_diff_summary(text_a, text_b, max_items=2):
        """Build short diff summary for forensic report readability."""
        tokens_a = HashSegmentation._normalize_text(text_a).split()
        tokens_b = HashSegmentation._normalize_text(text_b).split()

        matcher = difflib.SequenceMatcher(None, tokens_a, tokens_b)
        notes = []

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                continue
            old_piece = " ".join(tokens_a[i1:i2])[:80]
            new_piece = " ".join(tokens_b[j1:j2])[:80]
            if tag == "replace":
                notes.append(f"asli ({old_piece}) -> manipulasi ({new_piece})")
            elif tag == "delete":
                notes.append(f"dihapus ({old_piece})")
            elif tag == "insert":
                notes.append(f"ditambahkan ({new_piece})")

            if len(notes) >= max_items:
                break

        if not notes:
            return "perubahan terdeteksi pada format jarak: penambahan/pengurangan spasi (whitespace) atau enter (newline)"
        return "; ".join(notes)

    @staticmethod
    def _build_highlight_query(text, max_words=12, max_chars=120):
        """Build more exact but robust phrase query for PDF search-based highlighting."""
        if not text:
            return ""

        # Remove extra whitespace and normalize
        collapsed = re.sub(r"\s+", " ", text).strip()
        if not collapsed:
            return ""
            
        # If it's very short, use it as is
        if len(collapsed) < 20:
            return collapsed

        # Split into words and take a reasonable chunk from the middle/start
        words = collapsed.split()
        if len(words) <= max_words:
            return collapsed[:max_chars]
            
        # Use first chunk of words to avoid issues with fragmented lines
        return " ".join(words[:max_words])[:max_chars]

    @staticmethod
    def _build_highlight_query_from_diff(text_a, text_b, min_chars=5, max_chars=120):
        """Build highlight query from changed phrase(s) between baseline and candidate text."""
        tokens_a = HashSegmentation._normalize_text(text_a).split()
        tokens_b = HashSegmentation._normalize_text(text_b).split()
        if not tokens_b:
            return ""

        matcher = difflib.SequenceMatcher(None, tokens_a, tokens_b)
        candidates = []

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag not in ("replace", "insert"):
                continue

            # The changed text in the candidate document
            changed_piece = " ".join(tokens_b[j1:j2]).strip()
            if len(changed_piece) >= min_chars:
                candidates.append(changed_piece[:max_chars])

            # Try adding a bit of context if the change is very small
            context_start = max(0, j1 - 1)
            context_end = min(len(tokens_b), j2 + 1)
            contextual_piece = " ".join(tokens_b[context_start:context_end]).strip()
            if len(contextual_piece) >= min_chars:
                candidates.append(contextual_piece[:max_chars])

        if candidates:
            # Sort by length and return the longest candidate for better uniqueness
            return max(candidates, key=len)

        return ""

    @staticmethod
    def _group_pdf_segments_by_page(profile):
        """Group extracted segments by page and keep only comparable content blocks."""
        grouped = {}
        for seg in profile.get("segments", []):
            page_no = seg.get("page_no")
            if page_no is None:
                continue
            if page_no not in grouped:
                grouped[page_no] = {
                    "page_segment": None,
                    "blocks": [],
                }

            if seg.get("segment_type") == "page":
                grouped[page_no]["page_segment"] = seg
            else:
                grouped[page_no]["blocks"].append(seg)

        for page_data in grouped.values():
            page_data["blocks"].sort(key=lambda x: x.get("order_index", 0))

        return grouped

    @staticmethod
    def _best_segment_match(base_segment, candidate_segments, used_indexes):
        """Find best candidate segment for a baseline segment using text similarity."""
        best_idx = None
        best_score = -1.0

        for idx, candidate in enumerate(candidate_segments):
            if idx in used_indexes:
                continue

            score = difflib.SequenceMatcher(
                None,
                base_segment.get("canonical_text", ""),
                candidate.get("canonical_text", "")
            ).ratio()

            # Prefer same segment type to avoid unstable mapping.
            if base_segment.get("segment_type") != candidate.get("segment_type"):
                score -= 0.10

            if score > best_score:
                best_score = score
                best_idx = idx

        if best_idx is None:
            return None, 0.0
        return best_idx, best_score

    @staticmethod
    def compare_pdf_content_hashes(profile1, profile2):
        """Compare two PDF content profiles and compute manipulation percentages."""
        if profile1.get("error"):
            return {"error": profile1["error"]}
        if profile2.get("error"):
            return {"error": profile2["error"]}

        grouped1 = HashSegmentation._group_pdf_segments_by_page(profile1)
        grouped2 = HashSegmentation._group_pdf_segments_by_page(profile2)

        all_pages = sorted(set(grouped1.keys()) | set(grouped2.keys()))
        manipulated_sections = []
        detailed_changes = []
        page_integrity = []

        total_weight = 0.0
        changed_weight = 0.0
        total_segments = 0
        changed_segments = 0
        weighted_changed_segments = 0.0

        for page_no in all_pages:
            page1 = grouped1.get(page_no, {"blocks": [], "page_segment": None})
            page2 = grouped2.get(page_no, {"blocks": [], "page_segment": None})

            blocks1 = page1["blocks"]
            blocks2 = page2["blocks"]
            used_candidate_indexes = set()

            page_total_weight = 0.0
            page_changed_weight = 0.0

            for base_seg in blocks1:
                total_segments += 1
                weight = float(base_seg.get("weight", 1.0))
                page_total_weight += weight
                total_weight += weight

                best_idx, similarity = HashSegmentation._best_segment_match(
                    base_seg,
                    blocks2,
                    used_candidate_indexes,
                )

                if best_idx is None or similarity < HashSegmentation.PDF_SIMILARITY_THRESHOLD:
                    changed_segments += 1
                    segment_change_ratio = 1.0
                    changed_weight += weight * segment_change_ratio
                    page_changed_weight += weight * segment_change_ratio
                    weighted_changed_segments += segment_change_ratio

                    change_item = {
                        "page_no": page_no,
                        "label": base_seg.get("label", "Unknown Segment"),
                        "segment_type": base_seg.get("segment_type", "text"),
                        "status": "dihapus",
                        "similarity": round(similarity * 100, 2),
                        "change_ratio": round(segment_change_ratio, 4),
                        "impact_percentage": round(segment_change_ratio * 100.0, 2),
                        "highlight_query": "",
                        "baseline_bbox": base_seg.get("bbox"),
                        "explanation": "segmen asli tidak ditemukan dalam dokumen (kemungkinan dihapus)",
                        "text_before": base_seg.get("original_text", ""),
                        "text_after": "",
                    }
                    manipulated_sections.append(change_item)
                    detailed_changes.append(change_item)
                    continue

                used_candidate_indexes.add(best_idx)
                cand_seg = blocks2[best_idx]
                is_changed = base_seg.get("content_hash") != cand_seg.get("content_hash")

                if is_changed:
                    changed_segments += 1
                    # Partial manipulation score for hash mismatches based on content similarity.
                    segment_change_ratio = 1.0 - float(similarity)
                    segment_change_ratio = max(segment_change_ratio, HashSegmentation.PDF_MIN_PARTIAL_CHANGE)
                    changed_weight += weight * segment_change_ratio
                    page_changed_weight += weight * segment_change_ratio
                    weighted_changed_segments += segment_change_ratio

                    diff_summary = HashSegmentation._build_diff_summary(
                        base_seg.get("original_text", ""),
                        cand_seg.get("original_text", ""),
                    )
                    change_item = {
                        "page_no": page_no,
                        "label": base_seg.get("label", "Unknown Segment"),
                        "segment_type": base_seg.get("segment_type", "text"),
                        "status": "diubah",
                        "similarity": round(similarity * 100, 2),
                        "change_ratio": round(segment_change_ratio, 4),
                        "impact_percentage": round(segment_change_ratio * 100.0, 2),
                        "highlight_query": HashSegmentation._build_highlight_query_from_diff(
                            base_seg.get("original_text", ""),
                            cand_seg.get("original_text", ""),
                        ) or HashSegmentation._build_highlight_query(
                            cand_seg.get("original_text", "")
                        ),
                        "bbox": cand_seg.get("bbox"),
                        "baseline_bbox": base_seg.get("bbox"),
                        "explanation": diff_summary,
                        "text_before": base_seg.get("original_text", ""),
                        "text_after": cand_seg.get("original_text", ""),
                    }
                    manipulated_sections.append(change_item)
                    detailed_changes.append(change_item)

            # Inserted segments (exist in candidate but not matched to baseline)
            for idx, cand_seg in enumerate(blocks2):
                if idx in used_candidate_indexes:
                    continue

                total_segments += 1
                weight = float(cand_seg.get("weight", 1.0))
                total_weight += weight
                page_total_weight += weight
                changed_segments += 1
                segment_change_ratio = 1.0
                changed_weight += weight * segment_change_ratio
                page_changed_weight += weight * segment_change_ratio
                weighted_changed_segments += segment_change_ratio

                change_item = {
                    "page_no": page_no,
                    "label": cand_seg.get("label", "Unknown Segment"),
                    "segment_type": cand_seg.get("segment_type", "text"),
                    "status": "diubah",
                    "similarity": 0.0,
                    "change_ratio": round(segment_change_ratio, 4),
                    "impact_percentage": round(segment_change_ratio * 100.0, 2),
                    "highlight_query": HashSegmentation._build_highlight_query(
                        cand_seg.get("original_text", "")
                    ),
                    "bbox": cand_seg.get("bbox"),
                    "explanation": "segmen baru ditambahkan (modifikasi dokumen)",
                    "text_before": "",
                    "text_after": cand_seg.get("original_text", ""),
                }
                manipulated_sections.append(change_item)
                detailed_changes.append(change_item)

            # Fallback for pages without detectable blocks: compare page hash only.
            if page_total_weight == 0:
                seg1 = page1.get("page_segment")
                seg2 = page2.get("page_segment")
                if seg1 or seg2:
                    total_segments += 1
                    total_weight += 1.0
                    page_total_weight += 1.0

                    same_page_hash = seg1 and seg2 and seg1.get("content_hash") == seg2.get("content_hash")
                    if not same_page_hash:
                        changed_segments += 1
                        segment_change_ratio = 1.0
                        changed_weight += 1.0 * segment_change_ratio
                        page_changed_weight += 1.0 * segment_change_ratio
                        weighted_changed_segments += segment_change_ratio
                        
                        # Determine if it's likely a deletion or modification
                        status = "dihapus" if seg1 and not seg2 else "diubah"
                        explanation = "halaman dihapus dari dokumen" if status == "dihapus" else "konten halaman diubah"
                        
                        change_item = {
                            "page_no": page_no,
                            "label": f"Halaman {page_no}",
                            "segment_type": "page",
                            "status": status,
                            "similarity": 0.0,
                            "change_ratio": round(segment_change_ratio, 4),
                            "impact_percentage": round(segment_change_ratio * 100.0, 2),
                            "highlight_query": "",
                            "explanation": explanation,
                        }

            page_manipulation = (page_changed_weight / page_total_weight * 100.0) if page_total_weight > 0 else 0.0
            page_integrity.append({
                "page_no": page_no,
                "authenticity_percentage": round(100.0 - page_manipulation, 2),
                "manipulation_percentage": round(page_manipulation, 2),
            })

        manipulation_percentage = (changed_weight / total_weight * 100.0) if total_weight > 0 else 0.0
        authenticity_percentage = 100.0 - manipulation_percentage

        return {
            "identical": changed_weight == 0.0,
            "total_segments": total_segments,
            "modified_segments": changed_segments,
            "modified_segments_weighted": round(weighted_changed_segments, 4),
            "similarity_percentage": round(authenticity_percentage, 2),
            "authenticity_percentage": round(authenticity_percentage, 2),
            "manipulation_percentage": round(manipulation_percentage, 2),
            "page_integrity": page_integrity,
            "manipulated_sections": manipulated_sections,
            "changes": detailed_changes,
        }
    
    @staticmethod
    def visualize_differences(filepath, difference_map, grid_size):
        """Create visualization of different blocks.
        
        Args:
            filepath (str): Path to original image
            difference_map (list): List of block difference data
            grid_size (tuple): Grid dimensions
            
        Returns:
            PIL.Image: Image with highlighted different regions
        """
        try:
            img = Image.open(filepath).convert("RGB")
            overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)
            
            for block in difference_map:
                if block['is_different']:
                    bounds = block['bounds']
                    # Draw red semi-transparent rectangle
                    draw.rectangle(bounds, outline='red', width=3)
                    draw.rectangle(bounds, fill=(255, 0, 0, 80))
            
            # Composite overlay onto original image
            img_rgba = img.convert('RGBA')
            result = Image.alpha_composite(img_rgba, overlay)
            
            return result.convert('RGB')
        except Exception as e:
            print(f"Error visualizing differences: {e}")
            return None
    
    @staticmethod
    def create_heatmap(filepath, difference_map, grid_size):
        """Create heatmap showing modified regions.
        
        Args:
            filepath (str): Path to original image
            difference_map (list): List of block difference data
            grid_size (tuple): Grid dimensions
            
        Returns:
            PIL.Image: Heatmap visualization
        """
        try:
            img = Image.open(filepath).convert("RGB")
            width, height = img.size
            
            # Create heatmap overlay
            heatmap = Image.new('RGBA', (width, height), (0, 255, 0, 100))
            draw = ImageDraw.Draw(heatmap)
            
            for block in difference_map:
                bounds = block['bounds']
                if block['is_different']:
                    # Red for different blocks
                    draw.rectangle(bounds, fill=(255, 0, 0, 180))
                else:
                    # Green for identical blocks
                    draw.rectangle(bounds, fill=(0, 255, 0, 100))
                
                # Draw grid lines
                draw.rectangle(bounds, outline=(255, 255, 255, 255), width=1)
            
            # Composite
            img_rgba = img.convert('RGBA')
            result = Image.alpha_composite(img_rgba, heatmap)
            
            return result.convert('RGB')
        except Exception as e:
            print(f"Error creating heatmap: {e}")
            return None
