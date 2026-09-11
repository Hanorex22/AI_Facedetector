# Recommendation Engine & Optical Knowledge Base

The Recommendation Engine calculates a deterministic compatibility score from 0% to 100% for each spectacle frame against the customer's appearance profile.

## 1. Weighted Formula

$$\text{MatchScore} = \sum_{k} w_k \cdot S_k$$

Where default weights are:
- **Face Shape Compatibility ($S_{\text{shape}}$)**: 30%
- **Facial Proportion Compatibility ($S_{\text{prop}}$)**: 20%
- **Frame Size Fit ($S_{\text{size}}$)**: 15%
- **Eyebrow Top-Rim Compatibility ($S_{\text{brow}}$)**: 10%
- **Skin Tone & Undertone Harmony ($S_{\text{tone}}$)**: 10%
- **Color Contrast Compatibility ($S_{\text{contrast}}$)**: 10%
- **Customer Style Preference ($S_{\text{style}}$)**: 5%

*Total: 100% (Fully configurable via Admin API).*

---

## 2. Face Shape Rules

- **ROUND**:
  - *Prefer*: Rectangle, Square, Wayfarer, Geometric (adds angular contrast to soften roundness).
  - *Avoid*: Circular round, Soft oval.
- **OVAL**:
  - *Prefer*: Square, Round, Aviator, Wayfarer, Rectangle (balanced proportions suit most styles).
  - *Avoid*: Extremely oversized or narrow frames.
- **SQUARE**:
  - *Prefer*: Round, Oval, Aviator, Pilot, Cat Eye (curved silhouettes soften sharp jawlines).
  - *Avoid*: Strong square or boxy rectangle.
- **RECTANGLE / OBLONG**:
  - *Prefer*: Round, Oval, Wayfarer, Aviator, Deeper frames (balances face elongation).
  - *Avoid*: Narrow slim frames.
- **HEART**:
  - *Prefer*: Round, Oval, Rimless, Semi-rimless, Bottom-heavy frames (balances wider forehead).
  - *Avoid*: Heavy browlines or aggressive top-heavy cat-eyes.
- **DIAMOND**:
  - *Prefer*: Oval, Round, Cat-eye, Browline (highlights high cheekbones).
  - *Avoid*: Very narrow frames.
- **TRIANGLE / BASE-DOWN**:
  - *Prefer*: Cat-eye, Browline, Aviator (uplifts focal attention from wider jawline).
  - *Avoid*: Bottom-heavy frames.

---

## 3. Undertone & Color Palette

- **Warm**: Gold, Bronze, Warm Tortoise, Havana, Honey Amber, Olive, Warm Burgundy.
- **Cool**: Silver, Gunmetal, Polished Black, Slate Blue, Grey, Cool Burgundy, Crystal.
- **Neutral**: Black, Tortoise, Brown, Gold, Silver, Gunmetal, Transparent.

---

## 4. Deterministic Natural Language Explanations

Each frame recommendation provides a personalized rationale, e.g.:
> *"Your oval face shape pairs exceptionally well with this wayfarer design. Balanced oval proportions pair harmoniously with almost all silhouette shapes, especially structured geometric and classic frames. In addition, the Havana tortoise finish beautifully flatters your warm undertone and medium facial contrast."*
