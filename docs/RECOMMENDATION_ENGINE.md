# Recommendation Engine Technical Specification

The AI Spectacle Advisor recommendation engine computes compatibility scores using a multi-factor weighted algorithm:

```
Match Score = (Face Shape * 30%) +
              (Facial Proportion * 20%) +
              (Frame Size * 15%) +
              (Eyebrow Profile * 10%) +
              (Skin Tone * 10%) +
              (Color Contrast * 10%) +
              (Style Preference * 5%)
```

## Weights Configuration
Weights can be dynamically configured via API (`PUT /api/v1/admin/recommendation-rules`) or via environment settings in `backend/app/core/config.py`.

## Rules Knowledge Base
- **ROUND Face**: Prefers angular frames (Square, Rectangle, Wayfarer). Avoids soft round.
- **OVAL Face**: Balanced proportions; compatible with Square, Round, Aviator, Wayfarer.
- **SQUARE Face**: Prefers curved frames (Round, Oval, Aviator) to soften strong jawlines.
- **HEART Face**: Prefers bottom-heavy or light round/oval frames. Avoids top-heavy frames.
- **DIAMOND Face**: Prefers Cat-Eye, Browline, Oval, and Round frames.
- **WARM Undertone**: Prefers Gold, Bronze, Brown, Havana Tortoise, Olive.
- **COOL Undertone**: Prefers Silver, Gunmetal, Black, Deep Blue, Grey.
