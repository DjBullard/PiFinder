#!/usr/bin/bash

# Determine the current user and home directory
CURRENT_USER=$(whoami)
USER_HOME=$(eval echo ~$CURRENT_USER)

#systemctl stop dnsmasq
#systemctl stop hostapd
cp /etc/dhcpcd.conf.sta /etc/dhcpcd.conf
systemctl disable dnsmasq
systemctl disable hostapd
#systemctl restart dhcpcd
echo -n "Client" > "$USER_HOME/PiFinder/wifi_status.txt"
