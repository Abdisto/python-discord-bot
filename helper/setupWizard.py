#!/usr/bin/env python3.11
# don't use psycopg2

import subprocess
import os
import sys
sys.path.append(os.path.realpath('.'))

import inquirer
import argparse
import xml.etree.ElementTree as ET
from enum import Enum

import psycopg2
from configparser import ConfigParser
from pathlib import Path

class Sequence(Enum):
    TOKEN = 'setup discord_token'
    LAVALINK = 'setup lavalink credentials'
    PUBLICIP = 'setup public_ip for thumbnails and local songs path'
    STARTUP = 'setup bot auto startup'
    DATABASE = 'setup query database with postgres'

service_file_path = '/etc/systemd/system/discord_bot_script.service'
sh_file_path = f'{os.path.dirname(os.path.abspath(__file__))}/discord_bot.sh'
relative_path = f'{os.path.dirname(os.path.abspath(__file__))}'

def genShFile():
    sh_file_content = f'''#!/bin/bash
set -x
if tmux has-session -t discord_bot; then
    echo \'Discord bot is already running.\'
else
    cd {os.path.dirname(relative_path)}
    # Start the Discord bot in a detached screen session
    /usr/bin/tmux new-session -d -s discord_bot /bin/bash -c \'python3.10 botInit.py; exec /bin/bash\'
    echo \'Discord bot started.\'
fi'''
    os.chdir(relative_path)

    with open(sh_file_path, 'w') as file:
        file.write(sh_file_content)

def genServiceFile():
    service_file_content = f'''[Unit]
Description=discord-bot-script
[Unit]

Description=discordBot Service
After=lavalink.target

[Service]
Type=oneshot
ExecStart=/bin/su - {os.getlogin()} -c \'{relative_path}/discord_bot.sh\'

Restart=on-failure

RestartSec=5s

[Install]
WantedBy=multi-user.target'''

    os.chdir('/etc/systemd/system')

    with open(service_file_path, 'w') as file:
        file.write(service_file_content)

def configure_service():
    genShFile()
    genServiceFile()

    subprocess.run(['chmod', '+x', sh_file_path])
    subprocess.run(['chown', 'root', sh_file_path])
    subprocess.run(['chmod', '+x', service_file_path])

    subprocess.run(['systemctl', 'daemon-reload'])
    subprocess.run(['systemctl', 'start', 'discord_bot_script.service'])
    subprocess.run(['systemctl', 'enable', 'discord_bot_script.service'])


def get_config():
    try:
        tree = ET.parse(f'{relative_path}/config.xml')
        root = tree.getroot()
    except Exception:
        return None, None, None, None, None, None

    discord_token = root.find('.//discord_token').text
    lavalink_host = root.find('.//lavalink_host').text
    lavalink_port = root.find('.//lavalink_port').text
    lavalink_pass = root.find('.//lavalink_pass').text
    public_ip = root.find('.//public_ip').text
    local_songs_path = root.find('.//local_songs_path').text

    return discord_token, lavalink_host, lavalink_port, lavalink_pass, public_ip, local_songs_path

def set_sequence():
    setup_choice = [
        inquirer.Checkbox(
            'choice',
            message=f'What to setup?',
            choices=[instruction.value for instruction in Sequence],
        ),
    ]
    setup = inquirer.prompt(setup_choice)
    return setup

def config(sequence):
    discord_token, lavalink_host, lavalink_port, lavalink_pass, public_ip, local_songs_path = get_config()

    try:
        tree = ET.parse('config.xml')
        root = tree.getroot()
    except (FileNotFoundError, ET.ParseError):
        root = ET.Element('Config')
        tree = ET.ElementTree(root)
        if root.find('discord_token') is None:
            field = ET.SubElement(root, 'discord_token')
        if root.find('lavalink_host') is None:
            field = ET.SubElement(root, 'lavalink_host')
        if root.find('lavalink_pass') is None:
            field = ET.SubElement(root, 'lavalink_pass')
        if root.find('lavalink_port') is None:
            field = ET.SubElement(root, 'lavalink_port')
        if root.find('public_ip') is None:
            field = ET.SubElement(root, 'public_ip')
        if root.find('local_songs_path') is None:
            field = ET.SubElement(root, 'local_songs_path')

    processes_sequence = sequence['choice']

    if Sequence.TOKEN.value in processes_sequence:
        skip = None
        if discord_token != None:
            question = [
                inquirer.List(
                    'choice',
                    message=f'Discord Token already set. Change it? Token: {discord_token}',
                    choices=[('Yes', 1),
                    ('No', 0),
                    ('Print whole Token and continue', 2)],
                ),
            ]
            answer = inquirer.prompt(question)

            if answer['choice'] == 2:
                print(discord_token)

            if answer['choice'] == 0:
                skip = 1

        if skip == None:
            token_question = [inquirer.Text('discord_token', message='Input your discord token'),]
            token_answer = inquirer.prompt(token_question)

            field = root.find('discord_token')
            field.text = str(token_answer['discord_token'])

    if Sequence.LAVALINK.value in processes_sequence:
        lavalink_question = [
            inquirer.Text('lavalink_host', message=f'Input your lavalink host <default is localhost> [{lavalink_host}]'),
            inquirer.Text('lavalink_port', message=f'Input your lavalink port <default is 2333> [{lavalink_port}]'),
            inquirer.Text('lavalink_pass', message=f'Input your lavalink password <default is youshallnotpass> [{lavalink_pass}]'),
        ]
        lavalink_answer = inquirer.prompt(lavalink_question)

        root.find('lavalink_host').text = str(lavalink_answer['lavalink_host']) if str(lavalink_answer['lavalink_host']) != '' else lavalink_host if lavalink_host else'localhost'
        root.find('lavalink_port').text = str(lavalink_answer['lavalink_port']) if str(lavalink_answer['lavalink_port']) != '' else lavalink_port if lavalink_port else '2333'
        root.find('lavalink_pass').text = str(lavalink_answer['lavalink_pass']) if str(lavalink_answer['lavalink_pass']) != '' else lavalink_pass if lavalink_pass else 'youshallnotpass'

    if Sequence.PUBLICIP.value in processes_sequence:
        ip_question = [
            inquirer.Text('public_ip', message=f'Input the public ip address to your appache server for thumbnails. No trailing /'),
            inquirer.Text('local_songs_path', message=f'Input the songs path to your appache server for local songs <default is bot folder>')
        ]
        ip_answer = inquirer.prompt(ip_question)

        root.find('public_ip').text = str(ip_answer['public_ip']) if str(ip_answer['public_ip']) else None
        root.find('local_songs_path').text = str(ip_answer['local_songs_path']) if str(ip_answer['local_songs_path']) else Path(__file__).parent.parent / 'songs'

    tree.write("config.xml")

    if Sequence.STARTUP.value in processes_sequence:
        print('Setting up Startup scripts')
        configure_service()
        print('Finished successfully, please reboot your system.')

    if Sequence.DATABASE.value in processes_sequence:
        question = [
            inquirer.List(
                'choice',
                message=f'Is postgres alread installed?',
                choices=[('Yes', 1),
                ('No', 0)],
            ),
        ]
        answer = inquirer.prompt(question)
        if answer['choice'] == 0:
            subprocess.run(['sudo','apt','install','postgresql', 'postgresql-contrib'])

        database_question = [
            inquirer.Text('postgresql_host', message=f'Input your postgresql host <default is localhost>'),
            inquirer.Text('postgresql_base', message=f'Input your postgresql database name <default is discordQuery> DO NOT CHANGE'),
            inquirer.Text('postgresql_user', message=f'Input your postgresql user <default is postgres>'),
            inquirer.Text('postgresql_pass', message=f'Input your postgresql password <no default>'),
            inquirer.Text('postgresql_port', message=f'Input your postgresql password <defaults are 5432/5433>'),
        ]
        database_answer = inquirer.prompt(database_question)

        database_host = str(database_answer['postgresql_host']) if str(database_answer['postgresql_host']) else 'localhost'
        database_base = str(database_answer['postgresql_base']) if str(database_answer['postgresql_base']) else 'discordQuery'
        database_user = str(database_answer['postgresql_user']) if str(database_answer['postgresql_user']) else 'postgres'
        database_password = str(database_answer['postgresql_pass'])
        database_port = str(database_answer['postgresql_port']) if str(database_answer['postgresql_port']) else '5432'

        with open(Path(__file__).parent.parent / 'database.ini', 'w') as file:
            file.write(f'''[postgresql]
host={database_host}
database={database_base}
user={database_user}
password={database_password}
port={database_port}''')

        try:
            subprocess.run(["sudo", "-u", 'postgres', 'createdb', '-p', database_port, '-h', database_host, database_base], check=True)
        except subprocess.CalledProcessError as e:
            print(f"Error creating database: {e}")

        def get_db(filename='database.ini', section='postgresql'):
            parent_dir = Path(__file__).parent.parent
            file_path = parent_dir / filename

            parser = ConfigParser()
            parser.read(file_path)

            db = {}
            if parser.has_section(section):
                params = parser.items(section)
                for param in params:
                    db[param[0]] = param[1]
            else:
                raise Exception('Section {0} not found in the {1} file'.format(section, filename))

            return db

        conn = psycopg2.connect(**get_db())
        conn.autocommit = True

        cur = conn.cursor()

        cur.execute("CREATE TABLE IF NOT EXISTS tracks (id TEXT PRIMARY KEY, title TEXT, weight INT)")


def main():
    try:
        os.setuid(0)

        sequence = set_sequence()
        config(sequence)

    except Exception as e:
        print(f'Error occurred in main(), please consult the maintainer: {e}')


if __name__ == '__main__':
    main()
