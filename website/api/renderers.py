"""Module containing the API's response renderers."""

from django.utils.functional import Promise
from rest_framework_yaml.encoders import SafeDumper as BaseSafeDumper
from rest_framework_yaml.renderers import YAMLRenderer as BaseYAMLRenderer


class SafeDumper(BaseSafeDumper):
    """YAML dumper that knows DRF's error details and lazy translations."""

    def represent_text(self, data):
        """Return the YAML node of `data` as plain text.

        :param data: string subclass instance or lazy string
        :type data: object
        :return: :class:`yaml.ScalarNode`
        """
        return self.represent_str(str(data))


SafeDumper.add_multi_representer(str, SafeDumper.represent_text)
SafeDumper.add_multi_representer(Promise, SafeDumper.represent_text)


class YAMLRenderer(BaseYAMLRenderer):
    """YAML renderer able to render errors."""

    encoder = SafeDumper
