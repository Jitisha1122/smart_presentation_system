"""
ppt_module/ppt_reader.py
========================
Reads and controls PowerPoint presentations.
Extracts slide text for quiz generation context.
"""

import os
import copy
import logging
import threading
from pathlib import Path
from typing import List, Dict, Optional

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

logger = logging.getLogger(__name__)


class SlideContent:
    """Represents extracted content from a single slide."""

    def __init__(self, slide_index: int, title: str = "", body: str = "", notes: str = ""):
        self.slide_index = slide_index  # 0-based
        self.slide_number = slide_index + 1
        self.title = title
        self.body = body
        self.notes = notes
        self.full_text = f"{title}\n{body}".strip()

    def __repr__(self):
        return f"<Slide {self.slide_number}: {self.title[:40]}>"


class PPTReader:
    """
    Loads a PPTX file, extracts slide content, and provides
    methods to access slides by index or range.
    """

    def __init__(self, pptx_path: str):
        self.pptx_path = Path(pptx_path)
        if not self.pptx_path.exists():
            raise FileNotFoundError(f"PPTX not found: {pptx_path}")

        self.presentation = Presentation(str(self.pptx_path))
        self.slides: List[SlideContent] = []
        self._load_slides()

    def _load_slides(self):
        """Extract text content from all slides.
        Handles irregular shapes (non-placeholder text boxes, grouped shapes,
        custom elements) that may raise errors when accessed as placeholders.
        """
        self.slides.clear()
        for idx, slide in enumerate(self.presentation.slides):
            title = ""
            body_parts = []
            notes = ""

            for shape in slide.shapes:
                try:
                    # Skip shapes with no text
                    if not shape.has_text_frame:
                        continue
                    text = shape.text_frame.text.strip()
                    if not text:
                        continue
                    # Skip picture shapes
                    if shape.shape_type == 13:
                        continue

                    # Try to detect title placeholder safely
                    is_title = False
                    try:
                        if shape.placeholder_format is not None:
                            ph_idx = shape.placeholder_format.idx
                            if ph_idx == 0:
                                is_title = True
                    except Exception:
                        # Shape exists but is not a real placeholder — treat as body text
                        pass

                    if is_title:
                        title = text
                    else:
                        body_parts.append(text)

                except Exception as shape_err:
                    # Skip any shape that causes errors — don't crash the whole slide
                    logger.debug(f"Skipping shape on slide {idx+1}: {shape_err}")
                    continue

            # Extract speaker notes safely
            try:
                if slide.has_notes_slide:
                    notes_frame = slide.notes_slide.notes_text_frame
                    if notes_frame:
                        notes = notes_frame.text.strip()
            except Exception:
                notes = ""

            slide_content = SlideContent(
                slide_index=idx,
                title=title,
                body="\n".join(body_parts),
                notes=notes,
            )
            self.slides.append(slide_content)

        logger.info(f"PPTReader: Loaded {len(self.slides)} slides from {self.pptx_path.name}")

    def get_slide(self, index: int) -> Optional[SlideContent]:
        """Get slide by 0-based index."""
        if 0 <= index < len(self.slides):
            return self.slides[index]
        return None

    def get_slides_up_to(self, index: int) -> List[SlideContent]:
        """Get all slides from 0 to index (inclusive) — used for quiz context."""
        return self.slides[:index + 1]

    def get_context_text(self, up_to_index: int, max_chars: int = 4000) -> str:
        """
        Build a combined text context from slides 0..up_to_index.
        Used by the quiz generator as the knowledge base.
        """
        parts = []
        for slide in self.get_slides_up_to(up_to_index):
            if slide.title:
                parts.append(f"## Slide {slide.slide_number}: {slide.title}")
            if slide.body:
                parts.append(slide.body)

        combined = "\n\n".join(parts)
        if len(combined) > max_chars:
            combined = combined[-max_chars:]  # Use most recent content
        return combined

    @property
    def total_slides(self) -> int:
        return len(self.slides)

    def reload(self):
        """Reload slides from disk (e.g., after external edits)."""
        self.presentation = Presentation(str(self.pptx_path))
        self._load_slides()


class PPTController:
    """
    Controls presentation state: tracks current slide, injects
    temporary engagement slides, and handles resume logic.
    Does NOT permanently modify the original PPTX.
    """

    def __init__(self, pptx_path: str, output_dir: str = "/tmp"):
        self.pptx_path = Path(pptx_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.reader = PPTReader(str(self.pptx_path))
        self.current_slide_index = 0
        self.is_paused = False
        self._lock = threading.Lock()

        # Injected slides (temporary)
        self._injected_slide_file: Optional[Path] = None

    @property
    def total_slides(self) -> int:
        return self.reader.total_slides

    def advance_slide(self) -> Optional[SlideContent]:
        """Move to next slide. Returns None if at end."""
        with self._lock:
            if self.current_slide_index < self.total_slides - 1:
                self.current_slide_index += 1
                return self.reader.get_slide(self.current_slide_index)
            return None

    def go_to_slide(self, index: int) -> Optional[SlideContent]:
        """Jump to a specific slide index."""
        with self._lock:
            self.current_slide_index = max(0, min(index, self.total_slides - 1))
            return self.reader.get_slide(self.current_slide_index)

    def pause(self):
        with self._lock:
            self.is_paused = True
        logger.info(f"Presentation PAUSED at slide {self.current_slide_index + 1}")

    def resume(self):
        with self._lock:
            self.is_paused = False
        logger.info(f"Presentation RESUMED at slide {self.current_slide_index + 1}")

    def get_current_slide(self) -> Optional[SlideContent]:
        with self._lock:
            return self.reader.get_slide(self.current_slide_index)

    def get_context_for_quiz(self) -> str:
        """Return slide text up to (but not including) current slide for quiz generation."""
        with self._lock:
            ctx_idx = max(0, self.current_slide_index - 1)
            return self.reader.get_context_text(ctx_idx)

    def create_engagement_pptx(self, quiz_slides_content: List[Dict]) -> Path:
        """
        Create a temporary PPTX file with engagement/quiz slides.
        Does NOT modify the original file.
        Returns path to the temporary file.
        """
        prs = Presentation()
        prs.slide_width = self.reader.presentation.slide_width
        prs.slide_height = self.reader.presentation.slide_height

        blank_layout = prs.slide_layouts[1]  # Title and Content

        for slide_data in quiz_slides_content:
            slide = prs.slides.add_slide(blank_layout)

            # Title
            title_shape = slide.shapes.title
            if title_shape:
                title_shape.text = slide_data.get("title", "Quiz Time!")
                title_shape.text_frame.paragraphs[0].font.size = Pt(28)
                title_shape.text_frame.paragraphs[0].font.bold = True
                title_shape.text_frame.paragraphs[0].font.color.rgb = RGBColor(0x1A, 0x73, 0xE8)

            # Body / content
            body_placeholder = slide.placeholders[1] if len(slide.placeholders) > 1 else None
            if body_placeholder:
                tf = body_placeholder.text_frame
                tf.clear()
                content_lines = slide_data.get("content", "").split("\n")
                for i, line in enumerate(content_lines):
                    if i == 0:
                        tf.text = line
                    else:
                        p = tf.add_paragraph()
                        p.text = line
                    tf.paragraphs[i if i < len(tf.paragraphs) else -1].font.size = Pt(18)

        out_path = self.output_dir / "engagement_slides.pptx"
        prs.save(str(out_path))
        self._injected_slide_file = out_path
        logger.info(f"Engagement PPTX created: {out_path}")
        return out_path

    def cleanup_engagement_slides(self):
        """Remove temporary engagement slide file."""
        if self._injected_slide_file and self._injected_slide_file.exists():
            self._injected_slide_file.unlink()
            self._injected_slide_file = None
            logger.info("Engagement slides cleaned up.")
