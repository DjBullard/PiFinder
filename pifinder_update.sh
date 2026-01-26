#!/usr/bin/bash

# Determine the current user and home directory
CURRENT_USER=$(whoami)
USER_HOME=$(eval echo ~$CURRENT_USER)

git checkout release
git pull
source "$USER_HOME/PiFinder/pifinder_post_update.sh"

echo "PiFinder software update complete, please restart the Pi"

