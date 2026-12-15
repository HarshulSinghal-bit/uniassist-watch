# uni-assist watcher (Winter 2027/28)

Checks uni-assist's public course catalogue every 12 hours (06:07 and 18:07 IST) and sends a push notification to your iPhone when one of your programmes:
- appears in the **Winter Semester 2027/2028** catalogue, or
- switches to **open for application**.

It runs free on GitHub Actions and uses no Claude usage.

## Setup (about 10 minutes)

1. **iPhone:** install **ntfy** from the App Store. Tap **+** and subscribe to a topic with a long random name, e.g. `harshul-ua-7k3p9x2m`. Allow notifications. Anyone who knows the name can read it, so keep it random.
2. **GitHub:** create a new **private** repository (e.g. `uniassist-watch`) and upload these files, keeping the folder structure:
   - `uniassist_watch.py`
   - `.github/workflows/uniassist-watch.yml`
3. In the repo, go to **Settings → Secrets and variables → Actions → New repository secret**:
   - Name: `NTFY_TOPIC`
   - Value: your topic name from step 1
4. Go to **Actions**, enable workflows if asked, open **uni-assist watcher**, and click **Run workflow** once.
   You should get a notification within a minute saying "uni-assist watcher is running" with the current status.

After that it runs on its own. Notifications only come when something changes.

## What it watches
TUM (VPD), TU Berlin, TU Dresden CS, HPI/Potsdam, Paderborn CS, OVGU DKE, Hannover, Kiel CS, FU Berlin Data Science, Würzburg AI (VPD). Edit the `TARGETS` list in `uniassist_watch.py` to add or remove programmes.

## If you get "check failed"
uni-assist may block requests from GitHub's servers. You get one notification when that starts, not one every 12 hours. If it keeps failing, the fallback is checking manually at my.uni-assist.de → Course catalogue → Winter Semester 2027/2028.

## To stop it
Actions → uni-assist watcher → **…** → **Disable workflow**.
