# bist-hisse-puanlama

🇹🇷 [Türkçe](README.md) | 🇬🇧 **English**

A [Claude](https://claude.ai) skill that scores Borsa Istanbul (BIST) stocks out of 100 on 9 fundamental criteria, with built-in checks for Turkish inflation accounting (TMS 29 / IAS 29), currency effects and data quality.

> ⚠️ This skill is an analysis tool, not investment advice. Its scores are not sufficient on their own for any buy or sell decision.

## What it does

Give Claude a ticker or company name (e.g. `THYAO` or "Tüpraş") and the skill:

1. Pulls the company's full financial statements from İş Yatırım's financial statement service, and collects multiples and sector data from İş Yatırım, Fintables and Stockanalysis. KAP (the Public Disclosure Platform) is the reference when sources disagree.
2. Applies 20+ data-reliability rules and screens the company for legal risk (see below).
3. Writes the raw data to a JSON file and scores it with a deterministic Python script (`scripts/puanla.py`). The same data always gives the same score.
4. Assigns a band from the total score and veto rules: **Güçlü aday** (strong candidate), **İzle** (watch), **Fırsat yok** (no opportunity), or **Değerlendirilemez** (cannot be evaluated) if there is legal risk.
5. Reports the result as a table with sources, risks and data notes, and ends with a 2–3 sentence plain-language summary for non-technical readers. Reports are written in Turkish.
6. On request, turns the report into a shareable one-page **report card**: score scale, warnings, the 9-criterion breakdown and the plain summary on a single page (when Artifacts are enabled in Claude).

Current (v3.2) scores: the 14-stock test input [`examples/test-14-hisse-v3.2.json`](examples/test-14-hisse-v3.2.json). Older company reports produced with 2.x versions are in [`examples/eski-2x/`](examples/eski-2x/); they do not match current scores.

### Why it exists

Generic stock screeners break on Turkish data. Since year-end 2023, Turkish non-bank companies restate their financials for inflation, and a large share of profit often comes from non-cash monetary-position gains. As of October 2026, 41 listed companies keep their books in USD or EUR, and data sites define items such as EBITDA differently. Each rule in this skill comes from a real mistake an earlier version made on a real company.

## Sample output

Optional report card (SISE, September 2026 financials, analysed on 28 November 2026; the card is in Turkish):

<a href="assets/ornek-rapor-karti.png"><img src="assets/ornek-rapor-karti.png" alt="SISE report card: 42/100, Fırsat yok (no opportunity); warnings, 9-criterion breakdown and plain summary" width="560"></a>

*This is an analysis, not investment advice. The image is an example produced with data as of the stated date.*

The report table in the chat looks like this. MGROS (September 2026 financials), scored with v3.2. The company's entire trailing-12-month profit comes from inflation-accounting gains while its operations are loss-making. The skill catches this: P/E and ROE score 0 and the band is capped.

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

In plain words (translated from the Turkish report): "The company is currently losing money on its core business; all of the profit in its statements is a paper gain from inflation accounting. On the other hand, it has little debt and generates cash, so its score is middling. The next financial statements will show whether the core business returns to profit."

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

All thresholds are written in [`SKILL.md`](SKILL.md) and in the script. Current version: **v3.3.0** ([changelog](CHANGELOG.md), in Turkish).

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
6. **Foreign-currency reporters:** The functional currency is checked for every company (e.g. THYAO and EREGL use USD, TAVHL EUR). Net debt/EBITDA is computed in that currency, because the TRY-translated ratio is distorted by exchange rates.
7. **Inflation restatement:** Older years are brought to current money by chaining TÜİK CPI changes, and verified against the data providers' own restatement.
8. **One EBITDA definition:** EBITDA is always operating profit + depreciation; other sites' definitions are used only for cross-checks.
9. **Concession companies:** If most investment is booked outside fixed capex (power distribution, motorways, airports), FCF deducts total investing cash flow, net of financial investments.
10. **Same-source principle:** A current multiple is compared only with historical and sector values computed the same way. If two sources differ by more than 30% (e.g. because a site leaves other operating income and expenses out of EBITDA), the sector comparison is skipped.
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

Banks, insurers, factoring and leasing companies, and holdings that consolidate a bank (e.g. Koç, Sabancı) skip EV/EBITDA, Piotroski, FCF and Net debt/EBITDA; the remaining score is rescaled to 100. These skipped items do not count as missing data. Missing data is never estimated: if items that could not be found total no more than 25% of the score universe that applies to the company (25 of 100 points for industrials, 12 of the remaining 48 points for financials) the rest is rescaled, otherwise the result is "Yetersiz veri" (insufficient data).

## Installation

### Claude app (claude.ai / desktop)

1. **Download:** Get `bist-hisse-puanlama.zip` from the [latest release](../../releases/latest) (do not unzip it).
2. **Upload:** In Claude, open the **Plugins** page from the left sidebar (or **Settings → Plugins → Browse plugins**). Click **Add → Upload plugin** at the top right and drop the ZIP into the upload area. The skill then appears under **Settings → Plugins** as "Skill · By you".
3. **Check:**
   - **Settings → Capabilities → Create and edit files** must be on. Skills do not run without it, and the Python script that computes the score runs through it.
   - **Web search** must be enabled in the chat; the skill collects data from İş Yatırım, Fintables and KAP.
   - Sector data needs a browser (the Fintables peer-analysis page). In the desktop app, choose **Built-in browser** or Claude in Chrome under **Settings → Capabilities → Preferred browser**. Without a browser, sector items are excluded (see Known limitations).

Done. In a new chat, type `THYAO'yu puanla`.

### Claude Code (including the Code tab of the desktop app)

Install into your personal skills folder with one command:

```bash
git clone https://github.com/zikreddindurmuss/bist-hisse-puanlama.git ~/.claude/skills/bist-hisse-puanlama
```

On Windows PowerShell:

```powershell
git clone https://github.com/zikreddindurmuss/bist-hisse-puanlama.git "$HOME\.claude\skills\bist-hisse-puanlama"
```

To update, run `git pull` in that folder.

**Automatic updates (optional).** Add a scheduled task that pulls the latest version from GitHub every day. It only takes fast-forward updates (`--ff-only`): it never overwrites your local changes, and if the update conflicts with them that day's update is skipped.

On Windows PowerShell (daily at 09:00; if the computer is off at that time, it runs when it starts):

```powershell
$a = New-ScheduledTaskAction -Execute "git" -Argument "-C `"$HOME\.claude\skills\bist-hisse-puanlama`" pull --ff-only"
$t = New-ScheduledTaskTrigger -Daily -At 9am
$s = New-ScheduledTaskSettingsSet -StartWhenAvailable
Register-ScheduledTask -TaskName "bist-hisse-puanlama guncelleme" -Action $a -Trigger $t -Settings $s
```

To remove it: `Unregister-ScheduledTask -TaskName "bist-hisse-puanlama guncelleme"`.

On macOS and Linux (cron, daily at 09:00):

```bash
(crontab -l 2>/dev/null; echo '0 9 * * * git -C "$HOME/.claude/skills/bist-hisse-puanlama" pull --ff-only') | crontab -
```

**If you have already cloned the repo elsewhere** (e.g. to contribute), link the skill folder to that clone instead of keeping a second copy. Every change you make in the clone and every `git pull` then reaches Claude Code in the next session:

```powershell
New-Item -ItemType Junction -Path "$HOME\.claude\skills\bist-hisse-puanlama" -Target "C:\path\to\your\clone\bist-hisse-puanlama"
```

```bash
ln -s /path/to/your/clone/bist-hisse-puanlama ~/.claude/skills/bist-hisse-puanlama
```

Removing the link does not delete the clone: `Remove-Item "$HOME\.claude\skills\bist-hisse-puanlama"` (Windows) or `rm ~/.claude/skills/bist-hisse-puanlama` (macOS, Linux).

If you also uploaded the skill to the Claude app as a ZIP, Claude Code shows two skills with the same name and may pick the old one. To use only this installation in Claude Code, remove the uploaded copy under **Settings → Plugins**. The uploaded copy is not updated from GitHub; each new version has to be uploaded again as a ZIP.

## Usage

Just give Claude a ticker or company name. Example requests (Turkish or English both work; reports are in Turkish):

| Request | What you get |
|---|---|
| `THYAO'yu puanla` / `Score THYAO` | 9-criterion score table, band, risks, sources and a 2–3 sentence plain summary |
| `Is Turkish Airlines a buying opportunity right now?` | The same report; the skill answers with a score and band, never with buy/sell advice |
| `Score ASELS, TUPRS and BIMAS and rank them` | One report per company and a ranked summary table |
| `Score KCHOL and show the holding discount` | For holdings, solo net cash and NAV discount are added as information |
| `Make this report a card too` | After the report: a shareable one-page report card with the same information |
| `Which items in EREGL's score are borderline?` | After the report: items close to a threshold and whether the band could change |

One analysis takes about 5 minutes, and the optional report card about 2 more (see Known limitations).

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
- In some sectors (e.g. retailers buying on supplier credit), sites' EBITDA definitions can differ widely; the skill then skips the sector comparison, so the score rests on fewer items.
- The Fintables peer-analysis page needs a browser; users without a browser tool may end up with missing sector data. Sector items are then excluded and the score rests on fewer items.
- A stock analysis takes much longer and uses more of your usage than a quick question, because the skill reads dozens of pages and tables per company. In testing (SISE, November 2026) the analysis took about 5 minutes, the report card about 2 more, and together they used roughly 5% of the usage limit; the share depends on your plan. Asking for many companies at once may strain the limit.
- The company reports in `examples/eski-2x/` were produced with 2.x versions and do not match v3.2 scores (e.g. THYAO 55 in 2.x, 41 in v3.2). The difference comes from data-collection rules changed in v3.x, not from the script. Run `examples/test-14-hisse-v3.2.json` through the script for current scores.

## Contributing

Thresholds were tuned on real company analyses and are open to improvement. Send suggestions as issues or pull requests. If a proposal changes a threshold, please compare old and new scores for a few companies.

## License

[MIT](LICENSE)

## Disclaimer

This project is for education and personal analysis. Its scores are not investment advice; investment advisory services may only be provided by licensed institutions. Data comes from third-party sources and may be wrong, incomplete or delayed.
