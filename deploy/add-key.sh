#!/bin/bash
# Add one free API key to the bot. The key goes only into /etc/swingdesk.env on this VM: never into chat, git or the screen.
# Usage (in the VM's SSH window):   bash /home/desk/swing-desk/deploy/add-key.sh YOUTUBE_API_KEY
# Names the bot reads: YOUTUBE_API_KEY, EIA_API_KEY, COURTLISTENER_TOKEN, ERCOT_USERNAME, ERCOT_PASSWORD,
# ERCOT_SUBSCRIPTION_KEY, PJM_API_KEY, REDDIT_CLIENT_ID, REDDIT_SECRET, CONGRESS_API_KEY, BSKY_HANDLE, BSKY_APP_PASSWORD,
# TIINGO_API_KEY (prices before 2016; kept on this VM only, per Tiingo's personal-use terms),
# SEC_CONTACT_EMAIL (your email for the SEC, kept off the public repo),
# ALPACA_LAB_KEY and ALPACA_LAB_SECRET (the Galapagos lab: the SECOND paper account's keys, Dec 2 2026; paper keys only:
# the bot checks that Alpaca's live endpoint refuses them and won't use a key it accepts)
#
# The bot loads a new key when it restarts. Since Dec 1 2026 this script no longer restarts it on the spot (a restart ends
# any data job that is running, Faudel's rule of Nov 30): it asks the bot to restart at its first safe moment instead
# (no data job running, and not 9:25 AM-4:05 PM on a trading day). That is usually within a minute in the evening. The
# bot then tests the key on a real request and posts the result ("Key tests: ...").
set -e
NAME="$1"
NAMES="YOUTUBE_API_KEY EIA_API_KEY COURTLISTENER_TOKEN ERCOT_USERNAME ERCOT_PASSWORD ERCOT_SUBSCRIPTION_KEY PJM_API_KEY REDDIT_CLIENT_ID REDDIT_SECRET CONGRESS_API_KEY BSKY_HANDLE BSKY_APP_PASSWORD TIINGO_API_KEY SEC_CONTACT_EMAIL ALPACA_LAB_KEY ALPACA_LAB_SECRET"
case " $NAMES " in
  *" $NAME "*) [ -n "$NAME" ] || { echo "Give the key's name, e.g. TIINGO_API_KEY"; exit 1; } ;;
  *) echo "Unknown name '$NAME'. Use one of: $NAMES"; exit 1 ;;
esac
read -r -s -p "Paste $NAME, then press Enter (nothing shows while you paste): " VAL
echo
VAL="$(printf '%s' "$VAL" | tr -d '\r\n' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
if [ -z "$VAL" ]; then echo "Nothing pasted. No change."; exit 1; fi
sudo touch /etc/swingdesk.env
sudo sed -i "/^${NAME}=/d" /etc/swingdesk.env
printf '%s=%s\n' "$NAME" "$VAL" | sudo tee -a /etc/swingdesk.env >/dev/null
sudo chmod 600 /etc/swingdesk.env
echo "Saved $NAME ($(sudo grep -c "^${NAME}=" /etc/swingdesk.env) line, ${#VAL} characters)."
DIR="$(cd "$(dirname "$0")/.." && pwd)"
if sudo systemctl is-active --quiet swingdesk; then
  echo "$NAME" | sudo tee -a "$DIR/.restart_request" >/dev/null
  echo "The bot loads it at its first safe moment: no data job running, and not 9:25 AM-4:05 PM on a trading day."
  echo "You'll see a 'Key tests' note on the page when it's in."
else
  sudo systemctl restart swingdesk
  echo "The bot wasn't running, so it was started now with the new key."
fi
