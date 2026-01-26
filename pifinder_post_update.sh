
# Determine the current user and home directory
CURRENT_USER=$(whoami)
USER_HOME=$(eval echo ~$CURRENT_USER)

git submodule update --init --recursive
sudo pip install -r "$USER_HOME/PiFinder/python/requirements.txt"

# Set up migrations folder if it does not exist
if ! [ -d "$USER_HOME/PiFinder_data/migrations" ]
then
    mkdir "$USER_HOME/PiFinder_data/migrations"
fi

# v1.x.x
# everying prior to selecitve migrations
if ! [ -f "$USER_HOME/PiFinder_data/migrations/v1.x.x" ]
then
    source "$USER_HOME/PiFinder/migration_source/v1.x.x.sh"
    touch "$USER_HOME/PiFinder_data/migrations/v1.x.x"
fi

# v2.1.0
# Switch to Cedar
if ! [ -f "$USER_HOME/PiFinder_data/migrations/v2.1.0" ]
then
    source "$USER_HOME/PiFinder/migration_source/v2.1.0.sh"
    touch "$USER_HOME/PiFinder_data/migrations/v2.1.0"
fi

# v2.2.1
# Install libinput
if ! [ -f "$USER_HOME/PiFinder_data/migrations/v2.2.1" ]
then
    source "$USER_HOME/PiFinder/migration_source/v2.2.1.sh"
    touch "$USER_HOME/PiFinder_data/migrations/v2.2.1"
fi

# v2.2.2
# Enable host usb on usb-c port
if ! [ -f "$USER_HOME/PiFinder_data/migrations/v2.2.2" ]
then
    source "$USER_HOME/PiFinder/migration_source/v2.2.2.sh"
    touch "$USER_HOME/PiFinder_data/migrations/v2.2.2"
fi

# v2.4.0
# Switch detect to system process
if ! [ -f "$USER_HOME/PiFinder_data/migrations/v2.4.0" ]
then
    source "$USER_HOME/PiFinder/migration_source/v2.4.0.sh"
    touch "$USER_HOME/PiFinder_data/migrations/v2.4.0"
fi

# DONE
echo "Post Update Complete"

