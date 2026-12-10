# Astrotechengine ("Astro Quant Engine")

A rule-based engine that turns the day's sidereal planetary positions into a
market bias: **Teji** (bullish), **Mandi** (bearish) or **Sideways**. The rules
are encoded from the project's trading notes ("My Notes (2).docx", Mukesh Sir's
aspect rules, the *Argha-Martand* SBC table). Module docstrings cite the source
for each rule and flag any placeholders.

- API: `uvicorn app.main:app --port 8001` (OpenAPI docs at `/docs`)
- Gradio UI: `python gradio_app.py` (one button per engine, for manual testing)
- Fixed location: **Mumbai** (19.0760 N, 72.8777 E), `Asia/Kolkata`, Lahiri ayanamsa
- Requirements: `pyswisseph` (not `swisseph`, which on PyPI is an empty placeholder), `pytz`, `fastapi`, `uvicorn` (plus `gradio` for the UI). `swiss_engine.py` sets the ephemeris path to `./ephemeris`.

## Layout

```
app/
├── main.py            Registers all routers
├── models/schemas.py  Request/response models for POST endpoints
├── api/               Thin routers (one per engine) + debug.py
└── core/
    ├── config.py      ALL tunables: rashi groups, combust orbs, exaltation tables, aspect scores, rule weights, trend thresholds
    ├── swiss_engine.py   get_planetary_positions(dt) → D1 + D9 for 11 bodies + Ketu
    └── *_engine.py       One engine per concept (below)
```

## Engines

| Engine | Purpose |
|---|---|
| `swiss_engine` | Positions, speed, retrograde, nakshatra and navansh for Sun…Pluto, Rahu (mean node) and Ketu (Rahu + 180°) |
| `nakshatra_engine`, `tithi_engine`, `rashi_engine`, `navansh_engine` | Basic lookups; rashi is Teji or Mandi, navansh flags Barguttam (D1 == D9) |
| `combust_engine` | Asth (combustion) check using per-planet orbs from `config.COMBUST_DEGREES` |
| `aspect_engine` | Degree aspects scored via `config.ASPECT_SCORES` |
| `aspect_advanced_engine` | Full-day scan at 10-minute steps: aspect start/end, Jay/Prajay, 3-11 rule, special aspects, Buy/Sell |
| `sbc_engine` | Sarvatobhadra Chakra: 27 nakshatras + Abhijit vedh table, speed (madhyam gati) rule, `build_sbc_grid` for the UI |
| `yog_engine` | Paap/Shubh Khatri Yog (degree-based, 10° orb around the Moon) |
| `budh_engine` | Mercury special rules (BankNifty) |
| `reversal_engine` | Retro/combust/debilitated reversal of a planet's effect |
| `rashi_parivartan_engine` | Upcoming sign changes estimated from current speed |
| `shar_parivartan_engine` | Node crossings (ecliptic latitude N↔S) over a window; excludes Sun, Rahu and Ketu |
| `kp_engine` | KP intraday: 5-minute slots, 9:00–15:30 IST, Moon sub-lord and 5th/11th house lords → view → outcome |
| `hora_engine` | Planetary hours from sunrise/sunset (the source notes call it low-accuracy) |
| `sector_engine` | Sector bias from Mars/Mercury/Venus/Sun dignity. **Sector names are placeholders** |
| `yearly_engine` | Macro risk from clustering of Rahu/Ketu/Jupiter/Saturn/Uranus (simplified; no India natal chart) |
| `scoring_engine` | `final_score(planets, dt)`: the master aggregator |

## Daily score (`GET /predict/daily`)

`scoring_engine.final_score` sums 14 weighted rules plus two legacy terms:

| # | Rule | # | Rule |
|---|---|---|---|
| 01 | SBC Vedh | 08 | Budh Yog |
| 02 | Benefic/malefic drishti on Sun/Moon | 09 | Surya nakshatra sheet |
| 03 | Agni (1,5,9) / Jal (4,8,12) tarva rashi | 10 | Weekday ↔ nakshatra match |
| 04 | Sun & Moon nakshatra tendency | 11 | Planet info (exalted/debilitated/retro) |
| 05 | Planet power (own/friend/exalted) | 12 | Viprit Raj (combust + debilitated) and reversals |
| 06 | Sun/Moon at 0° | 13 | Purnima/Amavasya, Moon combust |
| 07 | Paap Khatri Yog | 14 | Moon Rashi Parivartan |
| — | Legacy: Moon rashi type | — | Legacy: Navansh Barguttam |

Each rule's weight is a `WEIGHT_*` constant in `config.py`, all set to 1.0. The
trend comes from the total:

| Score | Trend |
|---|---|
| ≥ 12 | Very Strong Teji |
| ≥ 4 | Teji |
| ≤ −12 | Very Strong Mandi |
| ≤ −4 | Mandi |
| otherwise | Sideways |

`confidence = min(|score| × 5, 95)`. The response also includes `breakdown`
(per-rule score, description and detail), the counts `teji_rules`,
`mandi_rules` and `neutral_rules`, `alerts` (one-sided market, big move), and
the raw `planets`.

### Adding a rule

1. Write `_rule_NN_name(planets) -> {"score", "description", "detail": [...]}` in `scoring_engine.py`.
2. Add a `WEIGHT_*` constant to `config.py` and multiply by it.
3. Append it to the `rules` list in `final_score`.
4. Optionally expose it under `api/debug.py` and add a button in `gradio_app.py` and in `Frontend/src/components/AstroLab.jsx`.

## Endpoints

See [API_REFERENCE.md](API_REFERENCE.md#astrotechengine). Most GET endpoints
accept an optional `date=YYYY-MM-DD`; if omitted, they use the current time in Mumbai.

## Tests

`tests/test_astro_data.py` and `tests/test_all_engines.py` are scripts with no
`test_` functions. Run them as modules (`python -m tests.test_all_engines`);
pytest will collect nothing.
