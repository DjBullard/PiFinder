
#!/usr/bin/bash

# Determine the current user and home directory
CURRENT_USER=$(whoami)
USER_HOME=$(eval echo ~$CURRENT_USER)

# Add and enable cedar-detect as system process
sudo cp "$USER_HOME/PiFinder/pi_config_files/cedar_detect.service" /lib/systemd/system/cedar_detect.service
sudo systemctl daemon-reload
sudo systemctl enable cedar_detect
