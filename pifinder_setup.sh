#!/usr/bin/bash
# This script installs the PiFinder software on a prepared Raspberry Pi OS.
# See https://pifinder.readthedocs.io/en/release/software.html for more info.


set -e

# Determine the current user and home directory
CURRENT_USER=$(whoami)
USER_HOME=$(eval echo ~$CURRENT_USER)

cd "$USER_HOME/"

sudo apt-get install -y git python3-pip samba samba-common-bin dnsmasq hostapd dhcpd gpsd

if [[ -d PiFinder/ ]]; then
   cd PiFinder/ && git config pull.rebase false && git pull
else
   git clone --recursive --branch release https://github.com/brickbots/PiFinder.git
fi
cd "$USER_HOME/PiFinder/" && sudo pip install -r python/requirements.txt

# Setup GPSD
sudo dpkg-reconfigure -plow gpsd
sudo cp "$USER_HOME/PiFinder/pi_config_files/gpsd.conf" /etc/default/gpsd

# data dirs
[[ -d "$USER_HOME/PiFinder_data" ]] || mkdir "$USER_HOME/PiFinder_data"
[[ -d "$USER_HOME/PiFinder_data/captures" ]] || mkdir "$USER_HOME/PiFinder_data/captures"
[[ -d "$USER_HOME/PiFinder_data/obslists" ]] || mkdir "$USER_HOME/PiFinder_data/obslists"
[[ -d "$USER_HOME/PiFinder_data/screenshots" ]] || mkdir "$USER_HOME/PiFinder_data/screenshots"
[[ -d "$USER_HOME/PiFinder_data/solver_debug_dumps" ]] || mkdir "$USER_HOME/PiFinder_data/solver_debug_dumps"
[[ -d "$USER_HOME/PiFinder_data/logs" ]] || mkdir "$USER_HOME/PiFinder_data/logs"
find "$USER_HOME/PiFinder_data" -type d -exec chmod 755 {} \;

# Wifi config
sudo cp "$USER_HOME/PiFinder/pi_config_files/dhcpcd."* /etc
sudo cp "$USER_HOME/PiFinder/pi_config_files/dhcpcd.conf.sta" /etc/dhcpcd.conf
sudo cp "$USER_HOME/PiFinder/pi_config_files/dnsmasq.conf" /etc/dnsmasq.conf
sudo cp "$USER_HOME/PiFinder/pi_config_files/hostapd.conf" /etc/hostapd/hostapd.conf
echo -n "Client" > "$USER_HOME/PiFinder/wifi_status.txt"
sudo systemctl unmask hostapd

# open permissions on wpa_supplicant file so we can adjust network config
sudo chmod 666 /etc/wpa_supplicant/wpa_supplicant.conf

# Samba config
sudo cp "$USER_HOME/PiFinder/pi_config_files/smb.conf" /etc/samba/smb.conf

# Hipparcos catalog
HIP_MAIN_DAT="$USER_HOME/PiFinder/astro_data/hip_main.dat"
if [[ ! -e $HIP_MAIN_DAT ]]; then
   wget -O "$HIP_MAIN_DAT" https://cdsarc.cds.unistra.fr/ftp/cats/I/239/hip_main.dat
fi

# Enable interfaces
grep -q "dtparam=spi=on" /boot/config.txt || \
   echo "dtparam=spi=on" | sudo tee -a /boot/config.txt
grep -q "dtparam=i2c_arm=on" /boot/config.txt || \
   echo "dtparam=i2c_arm=on" | sudo tee -a /boot/config.txt
grep -q "dtparam=i2c_arm_baudrate=10000" /boot/config.txt || \
   echo "dtparam=i2c_arm_baudrate=10000" | sudo tee -a /boot/config.txt
grep -q "dtoverlay=pwm,pin=13,func=4" /boot/config.txt || \
   echo "dtoverlay=pwm,pin=13,func=4" | sudo tee -a /boot/config.txt
grep -q "dtoverlay=uart3" /boot/config.txt || \
   echo "dtoverlay=uart3" | sudo tee -a /boot/config.txt
# Note: camera types are added lateron by python/PiFinder/switch_camera.py

# Disable unwanted services
sudo systemctl disable ModemManager

# Enable service
sudo cp "$USER_HOME/PiFinder/pi_config_files/pifinder.service" /lib/systemd/system/pifinder.service
sudo cp "$USER_HOME/PiFinder/pi_config_files/pifinder_splash.service" /lib/systemd/system/pifinder_splash.service
sudo cp "$USER_HOME/PiFinder/pi_config_files/cedar_detect.service" /lib/systemd/system/cedar_detect.service
sudo systemctl daemon-reload
sudo systemctl enable cedar_detect
sudo systemctl enable pifinder
sudo systemctl enable pifinder_splash

echo "PiFinder setup complete, please restart the Pi"

