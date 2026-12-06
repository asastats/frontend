"""Testing module for :py:mod:`languages.django_msgids`."""

import ast
import inspect

from django.contrib.auth import password_validation

from languages import django_msgids


def _strings(module):
    tree = ast.parse(inspect.getsource(module))
    return {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }


class TestDjangoMsgids:
    """Testing class for the copied Django password texts."""

    def test_django_msgids_module_runs_every_marked_call(self):
        assert django_msgids._django_msgids() is None

    def test_django_msgids_are_the_validators_own_texts(self):
        ours = _strings(django_msgids) - {django_msgids.__doc__}
        assert ours <= _strings(password_validation)
        assert len(ours) == 10
