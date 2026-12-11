#!/bin/bash
set -x
if tmux has-session -t discord_bot; then
    echo 'Discord bot is already running.'
else
    cd /home/abdist/python-discord-bot
    # Start the Discord bot in a detached screen session
    /usr/bin/tmux new-session -d -s discord_bot /bin/bash -c 'python3.11 botInit.py; exec /bin/bash'
    echo 'Discord bot started.'
fi
