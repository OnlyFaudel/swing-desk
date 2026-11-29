#!/bin/bash
# Add one free API key to the bot. The key goes only into /etc/swingdesk.env on this VM: never into chat, git or the screen.
# Usage (in the VM's SSH window):   bash /home/desk/swing-desk/deploy/add-key.sh YOUTUBE_API_KEY
# Names the bot reads: YOUTUBE_API_KEY, EIA_API_KEY, COURTLISTENER_TOKEN, ERCOT_USERNAME, ERCOT_PASSWORD,
# ERCOT_SUBSCRIPTION_KEY, PJM_API_KEY, REDDIT_CLIENT_ID, REDDIT_SECRET, CONGRESS_API_KEY, BSKY_HANDLE, BSKY_APP_PASSWORD,
# SEC_CONTACT_EMAIL (your email for the SEC, kept off the public repo)
set -e
NAME="$1"
case "$NAME" in
  YOUTUBE_API_KEY|EIA_API_KEY|COURTLISTENER_TOKEN|ERCOT_USERNAME|ERCOT_PASSWORD|ERCOT_SUBSCRIPTION_KEY|PJM_API_KEY|REDDIT_CLIENT_ID|REDDIT_SECRET|CONGRESS_API_KEY|BSKY_HANDLE|BSKY_APP_PASSWORD|SEC_CONTACT_EMAIL) ;;
  *) echo "Unknown name '$NAME'. Use one of: YOUTUBE_API_KEY EIA_API_KEY COURTLISTENER_TOKEN ERCOT_USERNAME ERCOT_PASSWORD ERCOT_SUBSCRIPTION_KEY PJM_API_KEY REDDIT_CLIENT_ID REDDIT_SECRET CONGRESS_API_KEY BSKY_HANDLE BSKY_APP_PASSWORD SEC_CONTACT_EMAIL"; exit 1 ;;
esac
read -r -s -p "Paste $NAME, then press Enter (nothing shows while you paste): " VAL
echo
VAL="$(printf '%s' "$VAL" | tr -d '\r\n' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
if [ -z "$VAL" ]; then echo "Nothing pasted. No change."; exit 1; fi
sudo touch /etc/swingdesk.env
sudo sed -i "/^${NAME}=/d" /etc/swingdesk.env
printf '%s=%s\n' "$NAME" "$VAL" | sudo tee -a /etc/swingdesk.env >/dev/null
sudo chmod 600 /etc/swingdesk.env
sudo systemctl restart swingdesk
echo "Saved $NAME ($(sudo grep -c "^${NAME}=" /etc/swingdesk.env) line, ${#VAL} characters) and restarted the bot."
