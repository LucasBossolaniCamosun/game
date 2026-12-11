#!/usr/bin/env bash
pip install pipenv
pipenv run pipenv install
python treasureweb/manage.py collectstatic --no-input
python treasureweb/manage.py makemigrations
python treasureweb/manage.py migrate
