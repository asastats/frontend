#!/bin/bash
# Cron mails any output: print only when there is a report under the header line.
cd {{ site_path }}/source/{{ app_name }}
output="$({{ site_path }}/venv/bin/python manage.py translation_reports --settings={{ django_settings }})"
status=$?
if [ "$(printf '%s\n' "$output" | wc -l)" -gt 1 ]; then
    printf '%s\n' "$output"
fi
exit $status
