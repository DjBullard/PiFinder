
#!/usr/bin/bash

# Determine the current user and home directory
CURRENT_USER=$(whoami)
USER_HOME=$(eval echo ~$CURRENT_USER)

# swap tetra3 submodule
git submodule sync
git submodule update --init --recursive

# Set up symlink
ln -s "$USER_HOME/PiFinder/python/PiFinder/tetra3/tetra3" "$USER_HOME/PiFinder/python/tetra3"

