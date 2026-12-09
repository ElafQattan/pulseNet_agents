# Scenario B: model comparison (same 19 tasks, paired by task, runs averaged)

## All five configurations averaged

| Model | Pass rate | 95% CI |
|---|---|---|
| qwen | 61% | 46%–76% |
| glm | 75% | 61%–87% |
| nano | 66% | 49%–83% |
| haiku | 87% | 76%–97% |

| Comparison | Difference | 95% CI (paired bootstrap) | Sign-flip p |
|---|---|---|---|
| glm − qwen | +14 pts | +5 to +23 | 0.006 |
| nano − qwen | +5 pts | -5 to +15 | 0.295 |
| haiku − qwen | +26 pts | +14 to +39 | 0.000 |
| nano − glm | -8 pts | -21 to +2 | 0.255 |
| haiku − glm | +13 pts | +2 to +26 | 0.077 |
| haiku − nano | +21 pts | +8 to +36 | 0.009 |

## base

| Model | Pass rate | 95% CI |
|---|---|---|
| qwen | 63% | 42%–82% |
| glm | 74% | 53%–89% |
| nano | 63% | 42%–84% |
| haiku | 84% | 68%–100% |

| Comparison | Difference | 95% CI (paired bootstrap) | Sign-flip p |
|---|---|---|---|
| glm − qwen | +11 pts | -5 to +28 | 0.308 |
| nano − qwen | +0 pts | -18 to +18 | 1.000 |
| haiku − qwen | +21 pts | +7 to +39 | 0.033 |
| nano − glm | -11 pts | -26 to +0 | 0.498 |
| haiku − glm | +11 pts | +0 to +26 | 0.498 |
| haiku − nano | +21 pts | +5 to +42 | 0.124 |

## playbook

| Model | Pass rate | 95% CI |
|---|---|---|
| qwen | 63% | 47%–79% |
| glm | 74% | 53%–95% |
| nano | 63% | 42%–84% |
| haiku | 89% | 74%–100% |

| Comparison | Difference | 95% CI (paired bootstrap) | Sign-flip p |
|---|---|---|---|
| glm − qwen | +11 pts | -12 to +32 | 0.291 |
| nano − qwen | +0 pts | -19 to +21 | 0.877 |
| haiku − qwen | +26 pts | +9 to +44 | 0.018 |
| nano − glm | -11 pts | -37 to +16 | 0.691 |
| haiku − glm | +16 pts | -11 to +42 | 0.453 |
| haiku − nano | +26 pts | +5 to +47 | 0.061 |
