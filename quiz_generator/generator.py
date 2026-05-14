"""
quiz_generator/generator.py
============================
High-quality educational MCQ generator for the AI Presentation Assistant.

Design principles:
  1. Claude API produces conceptual, exam-style questions — not text extraction.
  2. Local engine uses intelligent conceptual templates as fallback.
  3. Questions test UNDERSTANDING, definitions, applications, comparisons —
     never course codes, slide numbers, or raw metadata.
  4. All distractors are semantically plausible, topic-related, and academic.
  5. "None of the above" and meta-answers ("not covered in slides") are banned.

Question types generated:
  - Conceptual definition       "What is the primary function of X?"
  - Advantage/disadvantage      "Which is a key advantage of X?"
  - Application                 "In which scenario would X be used?"
  - Comparison                  "How does X differ from Y?"
  - Process/workflow step       "Which step comes after X in the process?"
  - True/False (conceptual)     "Which statement about X is correct?"
  - Fill-in-the-blank           "X is defined as ________"
  - Problem-solving             "A system needs Y. Which approach is best?"
"""

import re
import json
import logging
import random
import itertools
from typing import List, Optional, Dict, Tuple, Any
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


# =============================================================================
# Data classes
# =============================================================================

@dataclass
class KnowledgeItem:
    """One discrete piece of knowledge extracted from a slide."""
    term:        str
    explanation: str
    slide_title: str
    kind:        str  # bullet | definition | step | formula | sentence | title


@dataclass
class QuizQuestion:
    question_type:  str
    question:       str
    options:        List[str] = field(default_factory=list)
    correct_answer: Optional[str] = None
    explanation:    Optional[str] = None
    source_slide:   str = ""
    reveal_delay:   int = 4

    def to_display_text(self) -> str:
        lines = [f"❓  {self.question}\n"]
        if self.options:
            for i, opt in enumerate(self.options):
                prefix = f"  {chr(65+i)})" if self.question_type == "mcq" else "  •"
                lines.append(f"{prefix}  {opt}")
        elif self.question_type == "puzzle":
            lines.append("  💭  Think it through…")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "type":           self.question_type,
            "question":       self.question,
            "options":        self.options,
            "correct_answer": self.correct_answer,
            "explanation":    self.explanation,
            "source_slide":   self.source_slide,
            "reveal_delay":   self.reveal_delay,
        }


# =============================================================================
# Slide Content Extractor
# =============================================================================

class SlideExtractor:
    """
    Parses slide context text into KnowledgeItems.
    Skips metadata (course codes, presenter names, slide numbers).
    Title items are never used as question content.
    """

    DASH_RE = re.compile(r'\s*(?:—|–|-{1,2}|→)\s+')

    SKIP_PATTERNS = re.compile(
        r'^\s*(course\s*code|slide\s*\d+|www\.|http|@|©|'
        r'presented\s*by|university\s*of|department\s*of|'
        r'faculty\s*of|all\s*rights\s*reserved)',
        re.IGNORECASE,
    )

    def extract(self, context: str) -> List[KnowledgeItem]:
        items: List[KnowledgeItem] = []
        current_slide = "General"

        for line in context.splitlines():
            line = line.rstrip()
            if not line.strip():
                continue

            slide_match = re.match(r'^##\s*Slide\s*\d+:\s*(.+)', line)
            if slide_match:
                current_slide = slide_match.group(1).strip()
                continue  # Do NOT add title items

            clean = line.strip()
            clean = re.sub(r'^[•\-\*]\s*', '', clean).strip()
            if not clean or len(clean) < 5:
                continue
            if self.SKIP_PATTERNS.match(clean):
                continue

            def_match = re.match(r'^Definition:\s*(.+)', clean, re.IGNORECASE)
            if def_match:
                items.append(KnowledgeItem(
                    term=current_slide, explanation=def_match.group(1).strip(),
                    slide_title=current_slide, kind="definition"))
                continue

            step_match = re.match(r'^(\d+)\.\s+(.+)', clean)
            if step_match:
                items.append(KnowledgeItem(
                    term=f"Step {step_match.group(1)}",
                    explanation=step_match.group(2).strip(),
                    slide_title=current_slide, kind="step"))
                continue

            formula_match = re.match(r'^(.{3,35}?)\s*(?:=|:=|≈)\s*(.{3,80})', clean)
            if formula_match and len(clean) < 120:
                items.append(KnowledgeItem(
                    term=formula_match.group(1).strip(),
                    explanation=formula_match.group(2).strip(),
                    slide_title=current_slide, kind="formula"))
                continue

            parts = self.DASH_RE.split(clean, maxsplit=1)
            if len(parts) == 2 and 3 <= len(parts[0]) <= 60 and len(parts[1]) >= 5:
                items.append(KnowledgeItem(
                    term=parts[0].strip(), explanation=parts[1].strip(),
                    slide_title=current_slide, kind="bullet"))
                continue

            if len(clean) >= 20:
                colon_parts = clean.split(':', 1)
                if (len(colon_parts) == 2 and len(colon_parts[0]) < 40
                        and len(colon_parts[1].strip()) > 10
                        and not self.SKIP_PATTERNS.match(colon_parts[0].strip())):
                    items.append(KnowledgeItem(
                        term=colon_parts[0].strip(),
                        explanation=colon_parts[1].strip(),
                        slide_title=current_slide, kind="sentence"))
                else:
                    items.append(KnowledgeItem(
                        term=current_slide, explanation=clean,
                        slide_title=current_slide, kind="sentence"))

        logger.info(
            f"SlideExtractor: {len(items)} items from "
            f"{len(set(i.slide_title for i in items))} slides"
        )
        return items

    def get_terms(self, items: List[KnowledgeItem]) -> List[str]:
        seen, out = set(), []
        for item in items:
            t = item.term.strip()
            if t and t not in seen and len(t) > 3 and item.kind != "title":
                seen.add(t)
                out.append(t)
        return out

    def get_explanations(self, items: List[KnowledgeItem]) -> List[str]:
        seen, out = set(), []
        for item in items:
            e = item.explanation.strip()[:100]
            if (e and e not in seen and len(e) > 10
                    and "slide topic" not in e.lower()
                    and "not covered" not in e.lower()
                    and "this presentation" not in e.lower()):
                seen.add(e)
                out.append(e)
        return out

    def by_kind(self, items, *kinds):
        return [i for i in items if i.kind in kinds]

    def by_slide(self, items, slide):
        return [i for i in items if i.slide_title == slide]

    def slides(self, items):
        seen, out = set(), []
        for i in items:
            if i.slide_title not in seen:
                seen.add(i.slide_title)
                out.append(i.slide_title)
        return out

    def substantive_items(self, items: List[KnowledgeItem]) -> List[KnowledgeItem]:
        """Items with real educational content (not just titles or metadata)."""
        return [
            i for i in items
            if i.kind in ("bullet", "definition", "step", "formula", "sentence")
            and len(i.explanation) > 10
            and "slide topic" not in i.explanation.lower()
            and "this presentation" not in i.explanation.lower()
        ]


# =============================================================================
# Plausible distractor library (for when slide content can't supply enough)
# =============================================================================

_DISTRACTORS = {
    "advantage": [
        "Increased processing latency",
        "Reduced system accuracy",
        "Higher computational overhead",
        "Decreased output reliability",
        "Reduced scalability under load",
        "Increased susceptibility to errors",
    ],
    "sensor": [
        "Barometric pressure sensor",
        "Infrared temperature sensor",
        "Electrochemical pH sensor",
        "Piezoelectric vibration sensor",
        "Capacitive humidity sensor",
    ],
    "algorithm": [
        "Recursive backtracking",
        "Greedy approximation heuristic",
        "Divide and conquer",
        "Simulated annealing",
        "Branch and bound optimization",
    ],
    "component": [
        "Signal amplification module",
        "Power regulation circuit",
        "Data serialization layer",
        "Clock synchronization oscillator",
        "Memory address controller",
    ],
    "purpose": [
        "To compress raw data for archival storage",
        "To synchronize distributed system clocks",
        "To regulate voltage fluctuations in hardware",
        "To authenticate user identity sessions",
        "To encode forward error-correction bits",
        "To route network packets between subnets",
    ],
    "general": [
        "Decreases overall system efficiency",
        "Introduces overhead without measurable benefit",
        "Replaces human decision-making entirely",
        "Eliminates the need for periodic calibration",
        "Converts all analog signals to digital format",
        "Stores all intermediate computation results",
        "Reduces available network bandwidth",
        "Normalizes the output probability distribution",
        "Performs lossless data deduplication",
        "Implements a first-in first-out scheduling policy",
    ],
}


def _pick_distractors(n: int = 3, category: str = "general") -> List[str]:
    pool = _DISTRACTORS.get(category, _DISTRACTORS["general"])
    shuffled = list(pool)
    random.shuffle(shuffled)
    return shuffled[:n]


# =============================================================================
# Local conceptual question engine
# =============================================================================

class QuestionEngine:
    """
    Builds educational, conceptual MCQs from KnowledgeItems.
    All questions test understanding. Distractors are always plausible.
    Meta-answers ("None of the above", "not covered in slides") are forbidden.
    """

    def __init__(self, items: List[KnowledgeItem], extractor: SlideExtractor,
                 used_q: set = None):
        self.items       = items
        self.ex          = extractor
        self.sub         = extractor.substantive_items(items)
        self.terms       = extractor.get_terms(items)
        self.expls       = extractor.get_explanations(items)
        self.slide_names = extractor.slides(items)
        self._used_q     = used_q if used_q is not None else set()

    def build_unlimited(self, target: int) -> List[QuizQuestion]:
        builders = [
            self._definition_mcq,
            self._primary_purpose,
            self._advantage_mcq,
            self._application_mcq,
            self._comparison_mcq,
            self._step_order,
            self._formula_mcq,
            self._true_statement,
            self._which_technique,
            self._negative_mcq,
            self._poll,
            self._puzzle,
        ]

        guaranteed: List[QuizQuestion] = []
        if target >= 5:
            for fn in (self._poll, self._puzzle):
                q = self._try(fn)
                if q:
                    guaranteed.append(q)

        mcq_builders = [b for b in builders if b not in (self._poll, self._puzzle)]
        random.shuffle(mcq_builders)
        cycle = itertools.cycle(mcq_builders)

        result: List[QuizQuestion] = []
        max_attempts = target * 20
        attempts = 0
        while len(result) < (target - len(guaranteed)) and attempts < max_attempts:
            attempts += 1
            q = self._try(next(cycle))
            if q and self._is_unique(q):
                self._mark(q)
                result.append(q)

        all_q = result + guaranteed
        random.shuffle(all_q)
        if not all_q:
            all_q = self._fallback_questions(target)
        return all_q[:target]

    # ── helpers ───────────────────────────────────────────────────────────────

    def _try(self, fn) -> Optional[QuizQuestion]:
        try:
            return fn()
        except Exception as e:
            logger.debug(f"Builder {fn.__name__} error: {e}")
            return None

    def _is_unique(self, q: QuizQuestion) -> bool:
        return q.question[:60].lower().strip() not in self._used_q

    def _mark(self, q: QuizQuestion):
        self._used_q.add(q.question[:60].lower().strip())

    def _pick(self, *kinds) -> Optional[KnowledgeItem]:
        pool = [i for i in self.sub if not kinds or i.kind in kinds]
        return random.choice(pool) if pool else None

    def _wrong_expls(self, correct: str, n: int = 3) -> List[str]:
        pool = [e for e in self.expls if e[:80] != correct[:80] and len(e) > 8]
        random.shuffle(pool)
        return pool[:n]

    def _wrong_terms(self, correct: str, n: int = 3) -> List[str]:
        pool = [t for t in self.terms if t != correct and len(t) > 3]
        random.shuffle(pool)
        return pool[:n]

    def _pad(self, wrongs: List[str], needed: int = 3,
             cat: str = "general") -> List[str]:
        out = list(wrongs)
        if len(out) >= needed:
            return out[:needed]
        fillers = _pick_distractors(needed * 2, cat)
        for f in fillers:
            if f not in out and len(out) < needed:
                out.append(f)
        return out[:needed]

    def _opts(self, correct: str, wrongs: List[str],
              max_len: int = 90, cat: str = "general") -> Tuple[List[str], str]:
        c  = correct[:max_len]
        ws = self._pad([w[:max_len] for w in wrongs], 3, cat)
        opts = [c] + ws[:3]
        random.shuffle(opts)
        return opts, c

    # ── builders ──────────────────────────────────────────────────────────────

    def _definition_mcq(self) -> Optional[QuizQuestion]:
        item = self._pick("bullet", "definition")
        if not item or len(item.term) < 3 or item.term == item.slide_title:
            return None
        wrongs = self._wrong_expls(item.explanation)
        opts, correct = self._opts(item.explanation, wrongs, cat="purpose")
        q = random.choice([
            f"What is the primary function of {item.term}?",
            f"How is {item.term} best defined in this context?",
            f"Which of the following correctly describes {item.term}?",
            f"What does {item.term} refer to in this domain?",
        ])
        return QuizQuestion("mcq", q, opts, correct,
                            f"{item.term}: {item.explanation}",
                            item.slide_title, 4)

    def _primary_purpose(self) -> Optional[QuizQuestion]:
        item = self._pick("bullet", "definition", "sentence")
        if not item or len(item.term) < 4 or item.term == item.slide_title:
            return None
        wrongs = self._wrong_expls(item.explanation)
        opts, correct = self._opts(item.explanation, wrongs, cat="purpose")
        q = random.choice([
            f"What is the main purpose of {item.term}?",
            f"What role does {item.term} play in the overall system?",
            f"In the context of {item.slide_title}, what does {item.term} do?",
        ])
        return QuizQuestion("mcq", q, opts, correct,
                            f"{item.term}: {item.explanation}",
                            item.slide_title, 4)

    def _advantage_mcq(self) -> Optional[QuizQuestion]:
        kws = ("advantage", "benefit", "improve", "increase", "enhance",
               "better", "efficient", "accurate", "faster", "reliable",
               "precise", "automat", "optimal", "reduce error")
        # Exclude step items — "advantage of Step 2" is not meaningful
        pool = [i for i in self.sub
                if any(k in i.explanation.lower() for k in kws)
                and not i.term.startswith("Step ")]
        if not pool:
            pool = [i for i in self.sub if not i.term.startswith("Step ")]
        if not pool:
            return None
        item = random.choice(pool)
        wrongs = self._wrong_expls(item.explanation)
        opts, correct = self._opts(item.explanation, wrongs, cat="advantage")
        q = random.choice([
            f"Which of the following is a key advantage of {item.term}?",
            f"What primary benefit does {item.term} offer?",
            f"Which statement correctly identifies a strength of {item.term}?",
        ])
        return QuizQuestion("mcq", q, opts, correct,
                            f"{item.term}: {item.explanation}",
                            item.slide_title, 4)

    def _application_mcq(self) -> Optional[QuizQuestion]:
        kws = ("used", "detect", "predict", "classify", "segment", "recogni",
               "cluster", "model", "appli", "enable", "support", "diagnos",
               "generate", "control", "monitor", "measure", "track", "process")
        pool = [i for i in self.sub if any(k in i.explanation.lower() for k in kws)]
        if not pool:
            pool = self.sub
        if not pool:
            return None
        item = random.choice(pool)
        wrongs = self._wrong_expls(item.explanation)
        opts, correct = self._opts(item.explanation, wrongs, cat="purpose")
        q = random.choice([
            f"In which scenario is {item.term} most commonly applied?",
            f"What is a typical real-world use case for {item.term}?",
            f"Which application best demonstrates the use of {item.term}?",
        ])
        return QuizQuestion("mcq", q, opts, correct,
                            f"{item.term}: {item.explanation}",
                            item.slide_title, 4)

    def _comparison_mcq(self) -> Optional[QuizQuestion]:
        by_slide: Dict[str, List[KnowledgeItem]] = {}
        for item in self.sub:
            if item.term != item.slide_title:
                by_slide.setdefault(item.slide_title, []).append(item)
        valid = [(s, its) for s, its in by_slide.items() if len(its) >= 2]
        if not valid:
            return None
        slide, group = random.choice(valid)
        a, b = random.sample(group, 2)
        correct = (f"{a.term} {a.explanation[:55].rstrip(',.')}, "
                   f"while {b.term} {b.explanation[:55].rstrip(',.')}")
        wrongs = [
            f"{a.term} and {b.term} perform identical functions in the system",
            (f"{b.term} {a.explanation[:55].rstrip(',.')}, "
             f"while {a.term} {b.explanation[:55].rstrip(',.') }"),
            f"Both {a.term} and {b.term} are deprecated in modern implementations",
        ]
        opts, c = self._opts(correct, wrongs, max_len=110)
        return QuizQuestion(
            "mcq",
            f"What is the key difference between {a.term} and {b.term}?",
            opts, c,
            f"{a.term}: {a.explanation}. {b.term}: {b.explanation}.",
            slide, 5,
        )

    def _step_order(self) -> Optional[QuizQuestion]:
        steps = self.ex.by_kind(self.items, "step")
        by_slide: Dict[str, List[KnowledgeItem]] = {}
        for s in steps:
            by_slide.setdefault(s.slide_title, []).append(s)
        valid = [(sl, its) for sl, its in by_slide.items() if len(its) >= 3]
        if not valid:
            return None
        slide, group = random.choice(valid)
        target = random.choice(group)
        idx = group.index(target) + 1
        ordinals = {1:"first",2:"second",3:"third",4:"fourth",
                    5:"fifth",6:"sixth",7:"seventh",8:"eighth"}
        ordinal = ordinals.get(idx, f"step {idx}")
        correct = target.explanation
        wrongs = [s.explanation for s in group if s != target]
        random.shuffle(wrongs)
        opts, c = self._opts(correct, wrongs[:3])
        q = random.choice([
            f"In the {slide} process, which action represents the {ordinal} step?",
            f"Which of the following is the {ordinal} stage in the {slide} workflow?",
        ])
        return QuizQuestion("mcq", q, opts, c,
                            f"Step {idx} of {slide}: {target.explanation}",
                            slide, 4)

    def _formula_mcq(self) -> Optional[QuizQuestion]:
        formulas = self.ex.by_kind(self.items, "formula")
        if not formulas:
            formulas = [i for i in self.sub if "=" in i.explanation]
        if not formulas:
            return None
        item = random.choice(formulas)
        wrongs = self._wrong_expls(item.explanation)
        opts, c = self._opts(item.explanation, wrongs)
        q = random.choice([
            f"How is {item.term} mathematically expressed or calculated?",
            f"Which formula correctly defines {item.term}?",
            f"What is the correct expression for computing {item.term}?",
        ])
        return QuizQuestion("mcq", q, opts, c,
                            f"{item.term} = {item.explanation}",
                            item.slide_title, 4)

    def _true_statement(self) -> Optional[QuizQuestion]:
        pool = [i for i in self.sub
                if len(i.explanation) > 20 and i.term != i.slide_title]
        if len(pool) < 3:
            pool = self.sub
        if len(pool) < 3:
            return None
        true_item = random.choice(pool)
        true_stmt = f"{true_item.term}: {true_item.explanation[:80]}"
        others = [i for i in pool if i != true_item]
        random.shuffle(others)
        false_stmts = []
        pairs = list(zip(others, others[1:] + others[:1]))
        for a, b in pairs[:4]:
            false_stmts.append(f"{a.term}: {b.explanation[:80]}")
        if len(false_stmts) < 3:
            return None
        opts, correct = self._opts(true_stmt, false_stmts, max_len=95)
        return QuizQuestion(
            "mcq",
            f"Which of the following statements about {true_item.slide_title} is correct?",
            opts, correct,
            f"Correct: {true_item.term} — {true_item.explanation[:180]}",
            true_item.slide_title, 4,
        )

    def _which_technique(self) -> Optional[QuizQuestion]:
        pool = [i for i in self.sub if i.term != i.slide_title]
        if len(pool) < 4:
            return None
        item = random.choice(pool)
        wrongs = self._wrong_terms(item.term)
        if len(wrongs) < 3:
            return None
        opts, correct = self._opts(item.term, wrongs, max_len=70, cat="component")
        short_expl = item.explanation[:70].rstrip('.,')
        q = random.choice([
            f"Which component or technique is responsible for: {short_expl}?",
            f"What is used to achieve the following: {short_expl}?",
            f"Which of the following best performs this function: {short_expl}?",
        ])
        return QuizQuestion("mcq", q, opts, correct,
                            f"{item.term}: {item.explanation}",
                            item.slide_title, 4)

    def _negative_mcq(self) -> Optional[QuizQuestion]:
        if len(self.terms) < 4:
            return None
        real = random.sample(self.terms, min(3, len(self.terms)))
        fakes = [
            "Quantum entanglement controller",
            "Hyper-spectral fusion module",
            "Recursive eigen-decomposer",
            "Distributed photon aggregator",
            "Stochastic resonance buffer",
            "Non-linear phase discriminator",
            "Adaptive morphic classifier",
            "Holographic memory encoder",
        ]
        random.shuffle(fakes)
        wrong_term = next((f for f in fakes if f not in self.terms),
                          "Adaptive morphic classifier")
        slide_topic = self.slide_names[0] if self.slide_names else "this topic"
        options = real[:3] + [wrong_term]
        random.shuffle(options)
        return QuizQuestion(
            "mcq",
            f"Which of the following is NOT a concept discussed in the context of {slide_topic}?",
            options, wrong_term,
            (f"'{wrong_term}' is not discussed in these slides. "
             f"Actual concepts include: {', '.join(real)}."),
            slide_topic, 4,
        )

    def _poll(self) -> Optional[QuizQuestion]:
        if not self.slide_names:
            return None
        slide = random.choice(self.slide_names)
        items_here = [i for i in self.sub if i.slide_title == slide]
        term = random.choice(items_here).term if items_here else slide
        q = random.choice([
            f"How well do you understand the concept of {term}?",
            f"Rate your confidence in explaining {term} to a peer.",
            f"How clearly did the {slide} section make sense to you?",
        ])
        return QuizQuestion(
            "poll", q,
            ["Fully confident — I can explain it to others",
             "Mostly clear — just a few details to review",
             "Partially understood — need to revisit",
             "Not clear yet — would like more explanation"],
            None, f"Self-assessment for {slide}.", slide, 0,
        )

    def _puzzle(self) -> Optional[QuizQuestion]:
        pool = [i for i in self.sub
                if len(i.explanation) > 30 and i.term != i.slide_title]
        if not pool:
            pool = self.sub
        if not pool:
            return None
        item = random.choice(pool)
        q = random.choice([
            (f"Consider: {item.term} — {item.explanation[:90]}.\n\n"
             f"  Describe a real-world scenario where this would be applied."),
            (f"{item.term} is defined as: {item.explanation[:90]}.\n\n"
             f"  What problem does this solve, and where would you use it?"),
            (f"Think critically: if {item.term} were unavailable in a system, "
             f"what challenges might arise?\n\n"
             f"  (Context: {item.explanation[:80]})"),
        ])
        return QuizQuestion(
            "puzzle", q, [], None,
            f"Open reasoning. Key concept: '{item.term}' — {item.explanation[:200]}",
            item.slide_title, 5,
        )

    def _fallback_questions(self, count: int) -> List[QuizQuestion]:
        questions = []
        for slide in self.slide_names[:count]:
            questions.append(QuizQuestion(
                "poll",
                f"How confident are you in your understanding of the {slide} topic?",
                ["Fully understood", "Mostly clear",
                 "Need to review", "Not yet clear"],
                None, f"Slide: '{slide}'", slide, 0,
            ))
        return questions


# =============================================================================
# Claude API prompt — forces educational, conceptual MCQ generation
# =============================================================================

_API_SYSTEM = """\
You are an expert educational assessment designer specializing in \
university-level technical exam questions.

Your task: Generate high-quality, conceptual multiple-choice questions (MCQs) \
from the slide content provided by the user.

MANDATORY QUALITY RULES:

1. QUESTION STYLE — Must test UNDERSTANDING, not text extraction:
   ✗ BAD: "What is 'Course Code' according to the slides?"
   ✓ GOOD: "What is the primary function of a robotic actuator?"
   ✗ BAD: "According to the 'Robotics' slides, what is 'INT 349'?"
   ✓ GOOD: "Which sensor is commonly used for obstacle detection in autonomous robots?"

2. FORBIDDEN TOPICS (never generate questions about):
   - Course codes, slide numbers, file names, presenter names
   - University/department/faculty names
   - Dates of the presentation, page numbers, formatting
   - Any text that is not a technical or educational concept

3. REQUIRED QUESTION TYPES (use a mix):
   - Definition: "What is the primary function/role of X?"
   - Advantage: "Which is a key advantage of X?"
   - Application: "In which scenario is X most commonly used?"
   - Comparison: "How does X differ from Y?"
   - Process: "Which step comes after X in the Y process?"
   - True/false style: "Which statement about X is correct?"
   - Technique: "Which component/algorithm is used for Y?"

4. DISTRACTOR RULES — wrong options must be:
   ✓ Semantically plausible and topic-related
   ✓ Similar in length and style to the correct answer
   ✓ Academically believable (sound like real concepts)
   ✗ NEVER: "None of the above"
   ✗ NEVER: "not covered in these slides"
   ✗ NEVER: "A method from a different field"
   ✗ NEVER: "An approach not mentioned in this presentation"
   ✗ BAD example: "B) A slide topic covered in this presentation"
   ✓ GOOD example: "B) Reduce processing accuracy"

5. All 4 options should have similar lengths (balanced).

6. Return ONLY a valid JSON array — no preamble, no markdown fences.\
"""

_API_USER = """\
Slide topic(s): {titles}

Slide content:
\"\"\"
{context}
\"\"\"

Generate {count} exam-quality questions from the educational concepts above.

Return a JSON array where each object has:
  "type": "mcq" | "poll" | "puzzle"
  "question": question text
  "options": 4 strings for mcq/poll, [] for puzzle
  "correct_answer": exact match of one option (null for poll/puzzle)
  "explanation": brief explanation citing the concept
  "source_slide": slide title this question is based on
  "reveal_delay": 4 for mcq, 5 for puzzle, 0 for poll

Use mostly "mcq". Include 1 "poll" and 1 "puzzle" if count >= 5.\
"""

# Phrases that indicate a low-quality / meta question — reject these from API output
_BAD_PHRASES = [
    "course code", "slide number", "slide topic", "not covered in",
    "this presentation", "none of the above", "a method from a different field",
    "an approach not mentioned", "slide topic covered",
    "not covered in these slides",
]


# =============================================================================
# Public API
# =============================================================================

class AIQuizGenerator:
    """
    Entry point for quiz generation.
    Uses Claude API for conceptual questions; falls back to local engine.
    Never returns empty. Never crashes.
    """

    def __init__(self, api_key: str = None,
                 model: str = "claude-sonnet-4-20250514"):
        self.model      = model
        self.api_key    = api_key
        self._client    = None
        self._extractor = SlideExtractor()
        self._batch     = 0
        self._used_q: set = set()

    def _get_client(self):
        if self._client is None and self.api_key:
            try:
                import anthropic
                self._client = anthropic.Anthropic(api_key=self.api_key)
                logger.info("Anthropic API client ready.")
            except Exception as e:
                logger.warning(f"Anthropic init failed: {e}")
        return self._client

    def generate_batch(
        self,
        slide_context: str,
        slide_titles: List[str] = None,
        count: int = 7,
    ) -> List[QuizQuestion]:
        self._batch += 1
        titles = slide_titles or []

        if not slide_context or not slide_context.strip():
            logger.warning("Empty slide context — using titles only.")
            slide_context = "\n".join(
                f"## Slide: {t}" for t in titles) if titles else "## Slide: Presentation"

        client = self._get_client()
        if client:
            try:
                qs = self._via_api(slide_context, titles, count, client)
                if qs:
                    logger.info(f"API batch #{self._batch}: {len(qs)} questions")
                    return qs
            except Exception as e:
                logger.info(
                    f"API unavailable ({type(e).__name__}) — "
                    f"using local engine (this is fine)"
                )

        return self._via_local(slide_context, titles, count)

    def _via_api(self, context: str, titles: List[str],
                 count: int, client) -> List[QuizQuestion]:
        titles_str = ", ".join(titles) if titles else "(see content)"
        prompt = _API_USER.format(
            titles=titles_str,
            context=context[:4000],
            count=count,
        )
        resp = client.messages.create(
            model=self.model,
            max_tokens=3500,
            system=_API_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = resp.content[0].text.strip()
        raw = re.sub(r'^```(?:json)?\s*', '', raw, flags=re.MULTILINE)
        raw = re.sub(r'\s*```$',          '', raw, flags=re.MULTILINE).strip()

        items = json.loads(raw)
        out: List[QuizQuestion] = []
        for item in items[:count]:
            q = QuizQuestion(
                question_type  = item.get("type", "mcq"),
                question       = item.get("question", "").strip(),
                options        = item.get("options", []),
                correct_answer = item.get("correct_answer"),
                explanation    = item.get("explanation", "").strip(),
                source_slide   = item.get("source_slide",
                                          titles[-1] if titles else ""),
                reveal_delay   = int(item.get("reveal_delay", 4)),
            )
            if self._is_quality(q):
                out.append(q)
        return out

    def _is_quality(self, q: QuizQuestion) -> bool:
        """Reject questions that are metadata-based or have meta distractors."""
        if not q.question or len(q.question) < 10:
            return False
        q_lower = q.question.lower()
        if any(p in q_lower for p in _BAD_PHRASES):
            return False
        for opt in q.options:
            if any(p in opt.lower() for p in _BAD_PHRASES):
                return False
        return True

    def _via_local(self, context: str, titles: List[str],
                   count: int) -> List[QuizQuestion]:
        items = self._extractor.extract(context)
        if not items:
            logger.warning("Extraction returned 0 items — using title fallback")
            items = [
                KnowledgeItem(
                    term=t, explanation=f"Core concept in {t}",
                    slide_title=t, kind="sentence",
                )
                for t in (titles or ["Presentation"])
            ]
        engine = QuestionEngine(items, self._extractor, self._used_q)
        questions = engine.build_unlimited(count)
        logger.info(
            f"Local engine batch #{self._batch}: "
            f"{len(questions)} questions from "
            f"{len(set(i.slide_title for i in items))} slides, "
            f"{len(items)} items"
        )
        return questions
