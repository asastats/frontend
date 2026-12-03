"""Render the error pages and the privacy policy nginx serves as files.

One copy per language: ``404.html`` is English, ``404.hr.html`` Croatian, and
so on. nginx picks one by the language cookie, then ``Accept-Language`` (deploy
role `nginx`, `site_server_block.conf`). See docs/logbook.md.

Usage::

    python manage.py rendererrorpages
    python manage.py rendererrorpages --output /tmp/errorpages
"""

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.template import loader
from django.utils import translation

from utils.constants.core import TRANSLATED_FILES

#: The pages nginx serves itself; names must match `site_server_block.conf`.
NGINX_ERROR_PAGES = ("404.html", "403_csrf.html", "500.html", "503r.html")


def copy_name(name, code):
    """Return the file name of `name` in language `code`: English keeps the bare name.

    :param name: the served file name, such as ``404.html``
    :type name: str
    :param code: a code from ``settings.LANGUAGES``
    :type code: str
    :return: str
    """
    if code == settings.LANGUAGE_CODE:
        return name
    stem, _, suffix = name.rpartition(".")
    return f"{stem}.{code}.{suffix}"


class Command(BaseCommand):
    help = "Render the error pages and the privacy policy nginx serves, one per language."

    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            type=Path,
            default=settings.ERROR_PAGES_ROOT,
            help="directory to write into (default: settings.ERROR_PAGES_ROOT)",
        )

    def handle(self, *args, **options):
        output = options["output"]
        output.mkdir(parents=True, exist_ok=True)
        # The same context custom_server_error gives 500.html: no request.
        context = {"WEBSITE_URL": settings.WEBSITE_URL}
        pages = {name: name for name in NGINX_ERROR_PAGES} | TRANSLATED_FILES
        written = 0
        for code, _ in settings.LANGUAGES:
            with translation.override(code):
                for name, template in pages.items():
                    html = loader.get_template(template).render(context)
                    target = output / copy_name(name, code)
                    if target.exists() and target.read_text() == html:
                        continue
                    temporary = target.with_suffix(".tmp")
                    temporary.write_text(html)
                    temporary.chmod(0o644)  # nginx reads it, whatever the umask
                    temporary.replace(target)
                    written += 1
        # The deploy's changed_when reads this line.
        self.stdout.write(f"{written} error pages written to {output}")
