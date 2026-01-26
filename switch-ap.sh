#!/usr/bin/bash

# Determine the current user and home directory
CURRENT_USER=$(whoami)
USER_HOME=$(eval echo ~$CURRENT_USER)

cp /etc/dhcpcd.conf.ap /etc/dhcpcd.conf
systemctl enable dnsmasq
systemctl enable hostapd
echo -n "AP" > "$USER_HOME/PiFinder/wifi_status.txt"
#systemctl start dnsmasq
#systemctl start hostapd
#systemctl restart dhcpcd
