# bist-hisse-puanlama

🇬🇧 **English** | 🇹🇷 [Türkçe](README.tr.md)

A [Claude](https://claude.ai) skill that scores Borsa Istanbul (BIST) stocks out of 100 on 9 fundamental criteria, with built-in checks for Turkish inflation accounting (TMS 29 / IAS 29), currency effects and data quality.

> ⚠️ This skill is an analysis tool, not investment advice. Its scores are not sufficient on their own for any buy or sell decision.

## What it does

Give Claude a ticker or company name (e.g. `THYAO` or "Tüpraş") and the skill:

1. Pulls the company's full financial statements from İş Yatırım's financial statement service, and collects multiples and sector data from İş Yatırım, Fintables and Stockanalysis. KAP (the Public Disclosure Platform) is the reference when sources disagree.
2. Applies 20+ data-reliability rules and screens the company for legal risk (see below).
3. Writes the raw data to a JSON file and scores it with a deterministic Python script (`scripts/puanla.py`). The same data always gives the same score.
4. Assigns a band from the total score and veto rules: **Güçlü aday** (strong candidate), **İzle** (watch), **Fırsat yok** (no opportunity), or **Değerlendirilemez** (cannot be evaluated) if there is legal risk.
5. Reports the result as a table with sources, risks and data notes. Reports are written in Turkish.

### Why it exists

Generic stock screeners break on Turkish data. Since 2023, Turkish companies restate their financials for inflation, profits are often inflated by monetary-position gains, many large companies report in USD or EUR, and data sites disagree on definitions. Each rule in this skill comes from a real mistake an earlier version made on a real company.

## Sample output

MGROS (September 2026 financials), scored with v3.2. The company's entire trailing-12-month profit comes from inflation-accounting gains while its operations are loss-making. The skill catches this: P/E and ROE score 0 and the band is capped.

| Group | Item | Max | Score |
|---|---|---|---|
| Valuation | P/E – vs. own history | 6 | 0 (operating loss) |
| Valuation | P/E – vs. sector | 6 | excluded (only 4 values in sector median) |
| Valuation | EV/EBITDA – history / sector | 12 | excluded (outlier year, definition mismatch) |
| Valuation | P/B – history / sector | 11 | 11 |
| Profitability | ROE | 15 | 0 (operating loss) |
| Profitability | Piotroski F-Score (6/9) | 15 | 9 |
| Cash & balance sheet | FCF yield (after leases, 11.4%) | 8 | 8 |
| Cash & balance sheet | FCF consistency | 5 | 5 |
| Cash & balance sheet | Net debt / EBITDA (0.40) | 12 | 9.6 |
| Consistency | Profit / dividend record | 10 | 9 |
| | **Total (rescaled to 100)** | | **63 – İzle** |

Notes raised: "Operating loss – band capped at İzle", "Monetary gain is 476% of net profit; loss-making without it", "EV/EBITDA definition mismatch: own calculation 7.75, Fintables 2.34".

## Criteria

| Group | Criterion | Points | How it is measured |
|---|---|---|---|
| Valuation (35) | P/E | 12 | vs. own historical median (6) and sector median (6) |
| | EV/EBITDA | 12 | Historical (6) + sector (6) |
| | P/B | 11 | Historical (5.5) + sector (5.5) |
| Profitability & quality (30) | ROE | 15 | Absolute (7.5) + relative to sector (7.5) |
| | Piotroski F-Score | 15 | 9-point balance sheet quality test |
| Cash & balance sheet (25) | Free cash flow | 13 | FCF yield (8) + consistency over 3 years (5) |
| | Net debt / EBITDA | 12 | Leverage bands; net cash gets full points |
| Consistency (10) | Profit record | 6 | Profitable years out of the last 5 |
| | Dividend record | 4 | Years out of the same 5 with a cash dividend |

All thresholds are written in [`SKILL.md`](SKILL.md) and in the script. Current version: **v3.2** ([changelog](CHANGELOG.md), in Turkish).

## Bands and vetoes

| Total score | Band |
|---|---|
| 75–100 | Güçlü aday (strong candidate) |
| 55–74 | İzle (watch) |
| 0–54 | Fırsat yok (no opportunity) |
| — | Değerlendirilemez (legal or management risk; score invalid) |

A company that sits at its sector and historical average on every criterion scores about 54. Scoring 75 or more requires being clearly above average on most criteria.

Items are scored in steps, so a small price move can push an item across a threshold. The script lists items within 5% of a threshold together with their score on the other side, and flags "Bant duyarlı" (band-sensitive) if those items could move the total into another band.

Regardless of the total:
- If a trustee has been appointed to the company or its controlling shareholder, if there is a Capital Markets Board (SPK) criminal complaint or trading ban, or if the stock is under an exchange measure, the result is **Değerlendirilemez**.
- If equity is negative, the result is **Fırsat yok**.
- If judicial measures (asset freeze, travel ban, detention, etc.) were taken against the controlling shareholder or top management in the last 12 months, the band is capped at **İzle**, even if the measure was lifted.
- The band is also capped at **İzle** if there is a net loss over the last 4 quarters, an operating loss over the last 12 months, a Net debt/EBITDA score of 0, a Piotroski score of 2 or lower, stale data (rule 13), or if most of the free float is held by funds under liquidation (rule 15).

## Data reliability rules

Each rule comes from a mistake earlier versions made on real companies:

1. **True trailing 12 months:** "this year's period + last full year − last year's same period", instead of annualising nine months.
2. **Cross-check:** Net profit is computed both from KAP filings and from market cap ÷ P/E; a gap above 10% triggers a warning.
3. **Cyclical peak:** If trailing profit is positive and more than twice both the last full year and the 4-year median, P/E, ROE and EV/EBITDA use normalised (median) earnings. Stops refiners, airlines and steelmakers from looking cheap at the top of the cycle.
4. **Inflation accounting and outlier years:** For TRY reporters, historical medians use only 2023+ (inflation-adjusted) years. Years where profit or EBITDA was close to zero (P/E > 50, EV/EBITDA > 30) are excluded.
5. **Sector median:** The company, its subsidiaries and its parent are excluded; only positive P/E and EV/EBITDA values count. No sector comparison if there are fewer than 8 peers, or fewer than 5 values in a given multiple's median. Sector ROE median uses profitable peers only.
6. **Foreign-currency reporters:** The functional currency is checked for every company (e.g. THYAO and EREGL report in USD, TAVHL in EUR). Net debt/EBITDA is computed in that currency, because the TRY-translated ratio is distorted by exchange rates.
7. **Inflation restatement:** Older years are brought to current money by chaining TÜİK CPI changes, and verified against the data providers' own restatement.
8. **One EBITDA definition:** EBITDA is always operating profit + depreciation; other sites' definitions are used only for cross-checks.
9. **Concession companies:** If most investment is booked outside fixed capex (power distribution, motorways, airports), FCF deducts total investing cash flow, net of financial investments.
10. **Same-source principle:** A current multiple is compared only with historical and sector values computed the same way. If two sources differ by more than 30% (e.g. because of lease liabilities), the sector comparison is skipped.
11. **Inflation-accounting gain:** If the net monetary-position gain exceeds half of consolidated net profit, the report warns and shows P/E without it ("loss-making without the gain" if it exceeds profit). If profit is operational (operating profit ÷ pre-tax profit ≥ 0.8), only an info note is shown.
12. **Legal risk:** Every company is screened for trustees, SPK sanctions and exchange measures; if found, the score is invalid.
13. **Stale data:** If the price has more than halved since the balance sheet date, or the next statement is overdue, the report warns and caps the band.
14. **Earnings quality:** Warns if operating profit is less than half of pre-tax profit; with an operating loss, P/E and ROE score 0 and the band is capped. Also warns if part of the profit comes from tax income.
15. **Fund concentration:** Warns if funds of a single asset manager hold more than 20% of the free float; caps the band if those funds are being liquidated.
16. **Lease payments:** FCF is computed after lease principal payments, so airlines, retailers and telecoms do not look stronger than they are.
17. **Minority interests:** If minorities exceed 20% of equity, EV and FCF yield include them.
18. **Consolidation changes:** Warns if a major subsidiary entered or left consolidation.
19. **In-period dilution:** If share count rose through a rights issue or conversion after the last full year, Piotroski test 7 fails.
20. **Free float:** A liquidity note is shown if the free float is below 15%.

Banks, insurers, factoring and leasing companies, and holdings that consolidate a bank (e.g. Koç, Sabancı) skip EV/EBITDA, Piotroski, FCF and Net debt/EBITDA; the remaining score is rescaled to 100. Missing data is never estimated: if missing items total 25 points or less the rest is rescaled, otherwise the result is "Yetersiz veri" (insufficient data).

## Installation

### Claude app (claude.ai / desktop)

1. Download `bist-hisse-puanlama.zip` from the [Releases](../../releases/latest) page (it contains only `bist-hisse-puanlama/SKILL.md`).
2. Upload the ZIP in the skills section of Claude's settings.

The skill uses web search and a browser for one sector page, so web access must be enabled in Claude.

### Claude Code

Clone the repo into your personal skills folder:

```bash
git clone https://github.com/zikreddindurmuss/bist-hisse-puanlama.git ~/.claude/skills/bist-hisse-puanlama
```

## Usage

```
THYAO'ya bak
Score ASELS, TUPRS and BIMAS
```

For several companies you get one report each and a summary table sorted by score.

### Using the scoring script on its own

The scoring logic also works without Claude. Collect the data yourself and run:

```bash
python3 scripts/puanla.py examples/test-14-hisse-v3.2.json
```

`scripts/puanla.py` is an exact copy of the script at the end of `SKILL.md`. Input fields are documented in `SKILL.md` (in Turkish).

## Known limitations

- **This is a value screen.** It answers "is this company cheap and sound?", not "does growth justify today's price?". Re-rated growth companies (e.g. ASELS) score poorly on valuation.
- FCF can be negative during heavy investment periods; the report then shows a maintenance-capex FCF yield as information only.
- Historical multiples are behind paywalls on many sites; the skill works with open-source year-end values.
- Holding NAV discounts are shown as information only.
- Sector medians depend on the data provider's classification. For companies without a direct BIST peer (e.g. Tüpraş, Aselsan) the sector comparison is rough.
- Piotroski tests use the last two full fiscal years, as in the original method, so they miss the latest intra-year developments.
- The financial statement service depends on İş Yatırım's website; the JavaScript snippet in `SKILL.md` may need updating if the site changes.
- In lease-heavy sectors, sites' EBITDA and EV definitions can differ widely; the skill then skips the sector comparison, so the score rests on fewer items.
- The company reports in `examples/` were produced with 2.x versions; run `examples/test-14-hisse-v3.2.json` through the script for current scores.

## Contributing

Thresholds were tuned on real company analyses and are open to improvement. Send suggestions as issues or pull requests. If a proposal changes a threshold, please compare old and new scores for a few companies.

## License

[MIT](LICENSE)

## Disclaimer

This project is for education and personal analysis. Its scores are not investment advice; investment advisory services may only be provided by licensed institutions. Data comes from third-party sources and may be wrong, incomplete or delayed.
