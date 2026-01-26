
#!/usr/bin/bash

# install lib input
sudo apt install -y libinput10

# Add current user to input group
CURRENT_USER=$(whoami)
sudo usermod -G input -a "$CURRENT_USER"

