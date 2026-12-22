<p align="center">
  <img src=".github/assets/watsonbanner.png" alt="Watson" width="620">
</p>

<h1 align="center">Watson</h1>

<p align="center">
  <strong>CLI tool for phone number account lookups.</strong><br>
  Check supported services, follow live progress, and export results as JSON.
</p>

<p align="center">
  <code>Python 3.11+</code> &nbsp;·&nbsp;
  <code>Supported OS: Windows, macOS &amp; Linux</code> &nbsp;·&nbsp;
  <code>Text &amp; JSON</code> &nbsp;·&nbsp;
  <code>7 services</code>
</p>

<p align="center">
  <a href="#demo">Demo</a> &nbsp;·&nbsp;
  <a href="#installation">Installation</a> &nbsp;·&nbsp;
  <a href="#supported-services">Services</a> &nbsp;·&nbsp;
  <a href="#usage">Usage</a> &nbsp;·&nbsp;
  <a href="#options">Options</a>
</p>

---

## Demo

<p align="center">
  <img src=".github/assets/watsongif.gif" alt="Watson lookup with live progress and results" width="686">
</p>

The recording shows one run. Results depend on each service's response at the time of the lookup.

## Installation

**Requirements:** Python 3.11 or newer, Git, and an internet connection. Amazon and Snapchat also require Google Chrome or Playwright Chromium.

### Windows

Install [Python](https://www.python.org/downloads/windows/), [Git for Windows](https://git-scm.com/downloads/win), and [Google Chrome](https://www.google.com/chrome/). Then download Watson and install its dependencies in PowerShell:

```powershell
git clone https://github.com/morvein/watson.git
cd watson
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\watson.cmd PHONE_NUMBER
```

The launcher uses Watson's own `.venv`; activating it manually is unnecessary.
To use `watson` from any directory, add the folder containing `watson.cmd` to your user `PATH` and reopen your shell.

### macOS

Use **macOS 14+**, on Apple Silicon or Intel, with Python 3.11+ and Git. If you use [Homebrew](https://brew.sh/), install the prerequisites with:

```bash
brew install python git
```

Download and install Watson:

```bash
git clone https://github.com/morvein/watson.git
cd watson
sh setup.sh
./watson PHONE_NUMBER
```

### Linux

Use **Ubuntu 24.04+ or Debian 12+**, on x86-64 or ARM64, with Python 3.11+:

```bash
sudo apt update
sudo apt install -y git python3 python3-venv python3-pip

git clone https://github.com/morvein/watson.git
cd watson
sh setup.sh
./watson PHONE_NUMBER
```

The installer creates `.venv`, installs Python dependencies and downloads Chromium. On Linux, browser system dependencies may require your sudo password. Install from a desktop terminal for interactive CAPTCHA windows; automatic checks can run without a display. Other Linux distributions require equivalent system libraries and are not covered by these installation commands.

Both platforms use the same launcher and flags. No environment activation is needed. If your Python has a versioned name, use `PYTHON=python3.12 sh setup.sh`. You can also launch without executable permissions using `sh ./watson PHONE_NUMBER`, or directly with `.venv/bin/python watson.py PHONE_NUMBER`. The launcher works from another directory when called by its full path; add the project directory to `PATH` to call `watson` anywhere.

Create `.venv` separately on each machine. Do not copy the Windows environment to macOS/Linux; rename or remove the incompatible `.venv`, then run the installer. Watson never removes an existing environment automatically.

Native end-to-end checks on macOS and Linux have not been run in this Windows workspace. The browser runtime follows the [Playwright system requirements](https://playwright.dev/python/docs/intro).

### Browser selection

By default Watson uses installed Google Chrome and falls back to Playwright Chromium when Chrome is missing. To install Chromium manually in the active Python environment:

```bash
python -m playwright install --with-deps --no-shell chromium
```

Use `.venv/bin/python` on macOS/Linux or `.\.venv\Scripts\python.exe` on Windows in place of `python` when the environment is not active.

To force a browser on macOS/Linux:

```bash
WATSON_BROWSER=chromium ./watson PHONE_NUMBER
WATSON_BROWSER=chrome ./watson PHONE_NUMBER
```

`WATSON_BROWSER` accepts `auto` (default), `chrome`, or `chromium`. `WATSON_BROWSER_PATH` overrides selection with an absolute path to a Chrome/Chromium executable, useful for custom browser installations. On macOS, specify the executable inside the `.app`, not the application folder. Set these environment variables with `$env:WATSON_BROWSER = "chromium"` in PowerShell.

Replace `PHONE_NUMBER` with your own number in international format, including `+`.
Use `--region` with an ISO country code if the number has no international prefix.

## Supported services

| Service | Select with | Runs by default |
| --- | --- | :---: |
| Instagram | `--instagram` | Yes |
| Amazon | `--amazon` | Yes |
| Microsoft | `--microsoft` | Yes |
| Facebook | `--facebook` | Yes |
| Odnoklassniki | `--odnoklassniki` or `--ok` | Yes |
| Snapchat (unstable) | `--snapchat` | Yes |
| Zoho | `--zoho` | No — select explicitly |

**Snapchat is currently unstable.** Automatic lookups can succeed in one run and require CAPTCHA or time out in another, even for the same number. A CAPTCHA or timeout response leaves registration status unknown. Automatic checks stop after **25 seconds** by default. To allow more time, rerun with `watson PHONE_NUMBER --snapchat --timeout 50 --details` (or choose a higher timeout). Increasing the timeout does not guarantee a result; use `--snapchat-interactive` if the site requires manual CAPTCHA completion.

Select one or combine several service flags. The default run checks **six services**; Zoho runs only when requested.

## Usage

The examples use `watson` on Windows. On macOS and Linux, use `./watson` from the project folder; the same flags apply.

### Run a lookup

```powershell
# Default services
watson PHONE_NUMBER

# Select services
watson PHONE_NUMBER --instagram --microsoft

# Include additional fields and per-service timing
watson PHONE_NUMBER --details

# Check Zoho separately
watson PHONE_NUMBER --zoho
```

The comma-separated form is also supported: `watson PHONE_NUMBER --services instagram,amazon`.
Use either `--services` or individual service flags in a command.

### Export results

```powershell
# Print compact JSON
watson PHONE_NUMBER --json

# Save JSON while keeping formatted output
watson PHONE_NUMBER --output results.json
```

Nothing is saved by default. With `--output`, the file is updated as checks finish.

### Inspect before running

These commands do not send the number to a service:

```powershell
# List available methods and requirements
watson methods

# Preview the selected checks
watson PHONE_NUMBER --dry-run

# Inspect number formatting and metadata
watson normalize PHONE_NUMBER
```

Automatic Amazon browser checks have a 25-second total limit and a 15-second limit per browser operation. Automatic Snapchat checks have a 25-second total limit by default, including browser startup and CAPTCHA continuation. If no result is obtained, Watson suggests rerunning with `--timeout 50` or a higher value. An explicit `--timeout` replaces the Snapchat default and limits the entire run; it does not solve CAPTCHA. Use `--amazon-interactive` or `--snapchat-interactive` to complete CAPTCHA in the browser (up to 5 minutes). In interactive mode, the browser stays open after a result or error until you close its window; the result is then printed in the terminal. Ctrl+C cancels the run, and an explicit `--timeout` still limits the whole run.

## Reading the output

The live progress bar shows completed checks, elapsed time, estimated remaining time, and checks per second.

| Marker | Color | Meaning |
| :---: | --- | --- |
| `[+]` | Green | Registered — the service recognized the identifier at the lookup step |
| `[-]` | Purple | Not registered — the service did not find the identifier at that step |
| `[?]` | Red | Rate limit — no registration conclusion |
| `[!]` | Red | Unknown, authentication required, or manual action required |
| `[x]` | Red | Error — the check could not complete |

Available Odnoklassniki profile fields and Microsoft email hints appear below their service rows. Use `--details` for all available fields and per-service timing. Masked values stay masked; account data retains the service's original language.

<details>
<summary><strong>Example JSON output</strong></summary>

```powershell
watson +12025550123 --instagram --microsoft --json
```

```json
{
  "instagram": {"status": "registered"},
  "microsoft": {"status": "not registered"}
}
```

The number and results in this JSON example are fictional. JSON includes each service's status and any returned fields, omitting timestamps, method descriptions, and empty fields.

</details>

## Options

| Option or command | Purpose |
| --- | --- |
| `--json` | Print compact JSON instead of formatted output |
| `--output FILE` | Save results as JSON as checks complete |
| `--details` | Show additional fields and per-service timing |
| `--region CODE` | Set an ISO region for a number without `+` |
| `--dry-run` | Show the plan without network requests |
| `--timeout SECONDS` | Set an overall timeout; override Snapchat’s automatic 25-second default, e.g. `--timeout 50` |
| `--amazon-interactive` | Open Chrome for manual Amazon CAPTCHA |
| `--snapchat-interactive` | Open Chrome for manual Snapchat CAPTCHA |
| `methods` | List lookup methods and requirements |
| `normalize PHONE_NUMBER` | Show number formats and metadata locally |
| `open SERVICE` | Open a service's official page |

The short form `watson PHONE_NUMBER` allows identifier/recovery requests. With the explicit `check` subcommand, add `--allow-recovery`:

```powershell
watson check PHONE_NUMBER --instagram --allow-recovery
```

Press **Ctrl+C** to cancel. Each network operation has its own timeout.

## Lookup behavior

Checks stop before password submission or SMS/OTP requests. CAPTCHA alone does not confirm registration. A result applies to the specific sign-in or recovery step and does not verify number ownership. Service responses can change.

Amazon reuses a separate browser profile in `.watson/browser/amazon/` inside the Watson folder. Cookies and site verification data persist across interactive and automatic runs; your personal browser profile is not used. This folder is excluded from Git. Close an interactive Amazon window before starting another Amazon check.

To initialize the saved Amazon session, run `watson PHONE_NUMBER --amazon --amazon-interactive --details`, complete CAPTCHA if shown, then close the browser. A later `watson PHONE_NUMBER --amazon --details` reuses that session automatically. Amazon may still request CAPTCHA again; persistence does not guarantee automatic verification. Snapchat continues to use a temporary session.

---

Third-party attribution and license texts are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Tags

#osint #osintool #osinttool #osinttools #opensourceintelligence #socmint #socialmediaintelligence

#phonenumber #phonelookup #phonenumberlookup #accountlookup #accountdiscovery #socialmedia

#informationgathering #recon #reconnaissance #digitalfootprint #digitalinvestigation #cybersecurity #infosec #securitytools

#python #python3 #cli #opensource
