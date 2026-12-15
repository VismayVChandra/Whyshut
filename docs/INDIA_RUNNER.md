# The India runner

Some government sites, DRDO for one, refuse connections from outside India. GitHub's servers
are abroad, so those sources can't be scraped by the normal twice-daily run. Instead, a machine
in India scrapes them and pushes the results; the GitHub run then uses those results like any
other source.

```
India machine (6:00 am / 6:00 pm IST)          GitHub
  python -m whyshut.remote --push  ──push──▶  state/remote/drdo-vacancies.json
                                               └─▶ full scrape: every source, site, feeds and API updated
```

- Which sources: those with `runs_on: india` in `sources/sources.yaml` (now only `drdo-vacancies`).
- The machine needs **no secrets from the project**, only a key that can push to this one repo.
- If the machine stops reporting for 36 hours, the source counts as failing and the usual
  "Scraper broken" issue opens. When it comes back, the issue closes by itself.
- It pulls before each run, so fixes to scrapers reach it automatically.
- Each push starts a full scrape of every source, so the machine is also a backup clock:
  if GitHub skips a scheduled run (it sometimes does), the site still updates twice a day.

## What you need

Any machine in India that is on at 6 am and 6 pm and has Git and Python 3.12 or newer. Either of these works:

| Option | Cost | Notes |
|---|---|---|
| **Oracle Cloud "Always Free" VM** in the Mumbai or Hyderabad region | ₹0 | Best choice: always on, separate from anyone's personal files. Sign-up asks for a card to verify identity; Always Free VMs aren't charged. |
| A club member's PC that is usually on | ₹0 | Fine to start with. A run is skipped whenever the PC is off. |

**Safety:** the machine runs whatever code is on `main`. Use a machine or VM that holds nothing
private, and keep the club's rule that every change to `main` is reviewed.

## Setup on Linux (e.g. the Oracle VM, Ubuntu)

1. Install the tools:
   ```bash
   sudo apt update && sudo apt install -y git python3 python3-venv
   ```
2. Make a key that can push only to this repository:
   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/whyshut -N "" -C "whyshut india runner"
   cat ~/.ssh/whyshut.pub
   ```
   On GitHub: the repository's **Settings → Deploy keys → Add deploy key**. Paste the key,
   name it "India runner" and tick **Allow write access**.
3. Get the code:
   ```bash
   GIT_SSH_COMMAND="ssh -i ~/.ssh/whyshut" git clone git@github.com:VismayVChandra/Whyshut.git ~/whyshut
   cd ~/whyshut
   git config core.sshCommand "ssh -i ~/.ssh/whyshut"
   git config user.name "whyshut-india-runner"
   git config user.email "whyshut-india-runner@users.noreply.github.com"
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   ```
4. Try it without pushing; it should print `[ok ] drdo-vacancies` with some items:
   ```bash
   .venv/bin/python -m whyshut.remote
   git checkout -- state/remote   # throw the test result away
   ```
5. Schedule it. Run `crontab -e` and add the following line, which runs at 6:00 am and 6:00 pm IST.
   On the Oracle VM the clock is UTC, so 00:30 and 12:30 UTC are used:
   ```
   30 0,12 * * * cd ~/whyshut && .venv/bin/python -m whyshut.remote --push >> ~/whyshut-runner.log 2>&1
   ```

## Setup on Windows (a club member's PC)

1. Install [Git for Windows](https://git-scm.com/download/win) and Python 3.12+ from python.org.
2. Make the key in PowerShell:
   ```powershell
   ssh-keygen -t ed25519 -f "$HOME\.ssh\whyshut" -C "whyshut india runner"   # press Enter twice for no passphrase
   Get-Content "$HOME\.ssh\whyshut.pub"
   ```
   Then add it as a deploy key with write access, as in step 2 of the Linux setup.
3. Get the code:
   ```powershell
   $env:GIT_SSH_COMMAND = "ssh -i $HOME/.ssh/whyshut"
   git clone git@github.com:VismayVChandra/Whyshut.git "$HOME\whyshut"
   cd "$HOME\whyshut"
   git config core.sshCommand "ssh -i ~/.ssh/whyshut"
   git config user.name "whyshut-india-runner"
   git config user.email "whyshut-india-runner@users.noreply.github.com"
   py -m venv .venv; .venv\Scripts\pip install -r requirements.txt
   ```
4. Test with `.venv\Scripts\python -m whyshut.remote`, then run `git checkout -- state/remote`.
5. Schedule it with Task Scheduler, which also runs a missed run when the PC wakes up:
   ```powershell
   $dir = "$HOME\whyshut"
   $action = New-ScheduledTaskAction -Execute "$dir\.venv\Scripts\python.exe" -Argument "-m whyshut.remote --push" -WorkingDirectory $dir
   $triggers = @((New-ScheduledTaskTrigger -Daily -At 6am), (New-ScheduledTaskTrigger -Daily -At 6pm))
   $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable
   Register-ScheduledTask -TaskName "Whyshut India runner" -Action $action -Trigger $triggers -Settings $settings
   ```

## Checking it works

After a run, the repository gets a commit named "data: India runner results …", and a minute or
two later the site's DRDO openings are updated, and `site/data/health.json` shows DRDO as OK.

## Moving another source to the India runner

Add `runs_on: india` to its entry in `sources/sources.yaml`. No other change is needed.
