#!/bin/bash
output="$(cd {{ site_path }}/source/{{ app_name }}/;{{ site_path }}/venv/bin/python manage.py {{ item.name }} --settings={{ django_settings }})"
status=$?
if [[ {{ item.output }} ]] ; then
    exit $status
else
    echo $output
    exit $status
fi
