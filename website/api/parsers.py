"""Module containing the API's request parsers."""

import yaml
from rest_framework.exceptions import ParseError
from rest_framework_yaml.parsers import YAMLParser as BaseYAMLParser


class YAMLParser(BaseYAMLParser):
    """YAML parser answering 400 to any malformed body, not just some."""

    def parse(self, stream, media_type=None, parser_context=None):
        """Return the data parsed from `stream`.

        :param stream: request's body
        :type stream: file-like object
        :param media_type: request's media type
        :type media_type: str
        :param parser_context: additional parsing context
        :type parser_context: dict
        :return: object
        """
        try:
            return super().parse(stream, media_type, parser_context)
        except yaml.YAMLError as error:
            raise ParseError(f"YAML parse error - {error}") from error
